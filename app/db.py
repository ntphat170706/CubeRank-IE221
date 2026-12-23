"""Một kết nối cho mỗi thao tác. Giao dịch ghi được tuần tự hoá bằng BEGIN IMMEDIATE."""

import hashlib
import hmac
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.models.the_thuc import LuotThi, PhieuThi

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "runtime" / "cuberank.db"


@contextmanager
def database(path, write=False):
    # FastAPI có thể mở, dùng và đóng kết nối trên các luồng khác nhau
    # trong cùng yêu cầu. Mỗi yêu cầu vẫn có kết nối và giao dịch riêng.
    conn = sqlite3.connect(path, timeout=8, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
    finally:
        conn.close()


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(
        password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=67108864
    )
    return salt + ":" + digest.hex()


def verify(password, stored):
    return bool(stored) and hmac.compare_digest(
        password_hash(password, stored.split(":")[0]), stored
    )


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def initialize(path=DEFAULT, *, admin_password=None, seed=True):
    from .seed import cap_nhat_ten_mau, create_demo, import_archive

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with database(path) as db:
        db.executescript(
            "PRAGMA journal_mode=WAL;\n" + Path(__file__).with_name("schema.sql").read_text("utf-8")
        )
    with database(path, write=True) as db:
        if db.execute("SELECT 1 FROM accounts WHERE role='organizer'").fetchone():
            cap_nhat_ten_mau(db)
            return
        password = admin_password or secrets.token_urlsafe(12)
        db.execute(
            "INSERT INTO accounts(username,name,password_hash,role) VALUES ('admin','Ban tổ chức',?,'organizer')",
            (password_hash(password),),
        )
        if seed:
            import_archive(db)
            create_demo(db)
        if not admin_password:
            path.with_suffix(".admin.txt").write_text("admin\n" + password + "\n", encoding="utf-8")


ROUND_SELECT = """SELECT r.*, e.code, c.id competition_id,c.name competition,c.source
 FROM rounds r JOIN events e ON e.id=r.event_id JOIN competitions c ON c.id=e.competition_id"""


def read_cards(db, round_id, version):
    """Dựng lại phiếu theo thứ tự sửa, kể cả khi sửa lượt 1 sau lượt 5."""
    cards = db.execute(
        """SELECT c.id,a.name,
           (c.cutoff AND NOT EXISTS (
             SELECT 1 FROM revisions z WHERE z.card_id=c.id AND z.version>?
           )) AS cutoff FROM cards c
        JOIN registrations g ON g.id=c.registration_id JOIN accounts a ON a.id=g.user_id
        WHERE c.round_id=? ORDER BY a.name,c.id""",
        (version, round_id),
    ).fetchall()
    attempts = {c["id"]: {} for c in cards}
    for r in db.execute(
        """SELECT card_id,attempt_no,raw_cs,penalty_cs FROM revisions
          WHERE round_id=? AND version<=? ORDER BY version""",
        (round_id, version),
    ):
        attempts[r["card_id"]][r["attempt_no"]] = LuotThi(r["raw_cs"], r["penalty_cs"])
    return [
        PhieuThi(c["id"], c["name"], tuple(attempts[c["id"]].values()), bool(c["cutoff"]))
        for c in cards
    ]


def make_card(db, event, rnd, user, cutoff=False):
    db.execute(
        """INSERT OR IGNORE INTO registrations(event_id,user_id,approved) VALUES(?,?,1)""",
        (event, user),
    )
    return db.execute(
        """INSERT INTO cards(round_id,registration_id,event_id,cutoff)
        SELECT ?,id,?,? FROM registrations WHERE event_id=? AND user_id=?""",
        (rnd, event, cutoff, event, user),
    ).lastrowid
