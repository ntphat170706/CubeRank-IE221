"""Dữ liệu WCA độc lập với tài khoản thật và các lượt nhập thử."""

import csv
from itertools import groupby

from app.engine.xep_hang import BoXepHang
from app.models.the_thuc import EVENTS, FORMATS

from .db import ROOT, make_card, read_cards

ARCHIVE = ROOT / "data" / "vietnam_2025.csv"
LABELS = {"1": "Vòng 1", "2": "Vòng 2", "s": "Bán kết", "f": "Chung kết"}
TEN_GIAI_GOC = "Giải vô địch Rubik Việt Nam 2025"
TEN_GIAI_MAU = "Giải Rubik CubeRank mở rộng · Tranh hạng 2"


def cap_nhat_ten_mau(db):
    """Chỉ chuyển nhãn mặc định của dữ liệu mẫu cũ, giữ nguyên người dùng và điểm."""
    db.execute(
        """UPDATE accounts SET name='Thí sinh ' || name
        WHERE password_hash IS NULL AND username='@wca_' || name
        AND name GLOB 'VN[0-9][0-9][0-9]'"""
    )
    db.executemany(
        "UPDATE competitions SET name=? WHERE source=? AND name=?",
        [
            (TEN_GIAI_GOC, "archive", "Vietnam Championship 2025"),
            (TEN_GIAI_MAU, "demo", "CubeRank Open · Tranh hạng 2"),
        ],
    )


def records():
    with ARCHIVE.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            times = [int(row[f"t{i}"]) for i in range(1, 6) if row[f"t{i}"]]
            yield row, times


def person(db, username, name):
    db.execute(
        "INSERT OR IGNORE INTO accounts(username,name,role) VALUES(?,?,'competitor')",
        (username, name),
    )
    return db.execute("SELECT id FROM accounts WHERE username=?", (username,)).fetchone()[0]


def make_round(db, event, name, state):
    return db.execute(
        "INSERT INTO rounds(event_id,name,state,visibility) VALUES(?,?,?,'public')",
        (event, name, state),
    ).lastrowid


def save_times(db, rnd, stream):
    # WCA chỉ công bố kết quả lượt, không công bố thời điểm nhập liệu.
    db.executemany(
        """INSERT INTO revisions(round_id,version,card_id,attempt_no,raw_cs)
        VALUES(?,?,?,?,?)""",
        [(rnd, v, *item) for v, item in enumerate(stream, 1)],
    )
    db.execute("UPDATE rounds SET version=? WHERE id=?", (len(stream), rnd))


def import_archive(db):
    cid = db.execute(
        "INSERT INTO competitions(name,source) VALUES(?,'archive')", (TEN_GIAI_GOC,)
    ).lastrowid
    for code, group in groupby(records(), lambda pair: pair[0]["event"]):
        event = db.execute(
            "INSERT INTO events(competition_id,code) VALUES(?,?)", (cid, code)
        ).lastrowid
        fmt = FORMATS[EVENTS[code][1]]
        for label, entries in groupby(group, lambda pair: pair[0]["round"]):
            rnd = make_round(db, event, LABELS[label], "final")
            stream, expected = [], {}
            for row, xs in entries:
                user = person(db, "@wca_" + row["person"], "Thí sinh " + row["person"])
                card = make_card(db, event, rnd, user, len(xs) < fmt.so_luot)
                # Với Best of 3, cột average phụ không dùng để xếp hạng.
                best = int(row["best_cs"])
                score = best if EVENTS[code][1] == "bo3" else int(row["average_cs"] or 0)
                expected[card] = (int(row["rank"]), best if best > 0 else None, score or None)
                stream.extend((card, i, t) for i, t in enumerate(xs, 1))
            save_times(db, rnd, stream)
            actual = BoXepHang(fmt).xep_hang(read_cards(db, rnd, len(stream)))
            if {
                r.phieu.ma_phieu: (r.thu_hang, r.nhanh_nhat, r.thanh_tich) for r in actual
            } != expected:
                raise ValueError(f"Sai dữ liệu đối chiếu {code}/{label}")


def create_demo(db, *, ma_k_mau=None):
    """Tạo bản sao mới. Dừng trước lượt cuối của K, không sửa vòng lưu trữ."""
    cid = db.execute(
        "INSERT INTO competitions(name,source) VALUES(?,'demo')", (TEN_GIAI_MAU,)
    ).lastrowid
    event = db.execute("INSERT INTO events(competition_id,code) VALUES(?,'333')", (cid,)).lastrowid
    rnd = make_round(db, event, "Chung kết", "live")
    cards = {}
    for row, times in records():
        if row["event"] == "333" and row["round"] == "f":
            alias = "DFKBMGACEHILNJOP"[int(row["rank"]) - 1]
            # Chỉ bản minh họa có tài khoản K đăng nhập được. Không dò theo tên hiển thị.
            if alias == "K" and ma_k_mau is not None:
                user = ma_k_mau
            else:
                user = person(db, "@demo_" + alias, "Thí sinh " + alias)
            cards[alias] = (make_card(db, event, rnd, user), times)
    stream = [
        (cards[p][0], i + 1, cards[p][1][i])
        for group in ("ABCE", "GHJM", "FILN", "DOPK")
        for i in range(5)
        for p in group
    ]
    save_times(db, rnd, stream[:-1])
    return {"round_id": rnd, "card_id": cards["K"][0], "rival_id": cards["F"][0], "version": 79}
