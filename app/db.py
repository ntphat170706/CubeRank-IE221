"""Mỗi giao dịch dùng một kết nối riêng. BEGIN IMMEDIATE tuần tự hóa các lần ghi."""

import hashlib
import hmac
import re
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
    # token_hex(16) và kết quả scrypt 64 byte, cùng biểu diễn ở hệ 16.
    if not isinstance(stored, str) or not re.fullmatch(r"[0-9a-f]{32}:[0-9a-f]{128}", stored):
        return False
    salt, _ = stored.split(":")
    return hmac.compare_digest(password_hash(password, salt), stored)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _nang_cap_ma_don(db):
    """SQLite không hỗ trợ thêm AUTOINCREMENT bằng ALTER COLUMN."""
    ddl = db.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='registrations'"
    ).fetchone()[0]
    if "AUTOINCREMENT" in ddl.upper():
        return

    columns = {r["name"] for r in db.execute("PRAGMA table_xinfo(registrations)")}
    if columns != {"id", "event_id", "user_id", "approved"}:
        raise sqlite3.OperationalError("Cấu trúc bảng đăng ký không được hỗ trợ")

    # Giữ các chỉ mục và trigger do người vận hành bổ sung. Các ràng buộc
    # UNIQUE của bảng tự tạo lại chỉ mục khi tạo bảng mới.
    objects = db.execute(
        """SELECT sql FROM sqlite_master WHERE tbl_name='registrations'
           AND type IN ('index','trigger') AND sql IS NOT NULL"""
    ).fetchall()
    db.execute("""CREATE TABLE registrations_new(
        id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER NOT NULL REFERENCES events,
        user_id INTEGER NOT NULL REFERENCES accounts, approved INTEGER NOT NULL DEFAULT 0,
        UNIQUE(event_id,user_id), UNIQUE(id,event_id)
    )""")
    db.execute("""INSERT INTO registrations_new(id,event_id,user_id,approved)
                  SELECT id,event_id,user_id,approved FROM registrations""")
    db.execute("DROP TABLE registrations")
    db.execute("ALTER TABLE registrations_new RENAME TO registrations")
    for row in objects:
        db.execute(row[0])
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise sqlite3.IntegrityError("Lỗi khóa ngoại khi nâng cấp bảng đăng ký")


def initialize(path=DEFAULT, *, admin_password=None, seed=True):
    from .seed import cap_nhat_ten_mau, create_demo, import_archive

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with database(path) as db:
        # Chỉ tắt kiểm tra khóa ngoại trên kết nối khởi tạo để thay bảng
        # cha của cards. executescript kết thúc giao dịch cũ trước khi chạy.
        db.executescript(
            "PRAGMA journal_mode=WAL;\nPRAGMA foreign_keys=OFF;\nBEGIN IMMEDIATE;\n"
            + Path(__file__).with_name("schema.sql").read_text("utf-8")
        )
        _nang_cap_ma_don(db)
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
