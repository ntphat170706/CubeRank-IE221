"""Các câu SQL thao tác điểm và tra soát."""

from app.db import ROUND_SELECT


def vong_thi(db, rid):
    return db.execute(ROUND_SELECT + " WHERE r.id=?", (rid,)).fetchone()


def ma_phieu(db, rid, uid):
    return db.execute(
        """SELECT c.id FROM cards c JOIN registrations g ON g.id=c.registration_id
           WHERE c.round_id=? AND g.user_id=?""",
        (rid, uid),
    ).fetchone()


def ghi_luot(db, rid, version, cid, number, raw, penalty, actor, reason):
    db.execute(
        """INSERT INTO revisions(round_id,version,card_id,attempt_no,raw_cs,penalty_cs,actor,reason)
        VALUES(?,?,?,?,?,?,?,?)""",
        (rid, version, cid, number, raw, penalty, actor, reason),
    )
    db.execute("UPDATE rounds SET version=? WHERE id=?", (version, rid))


def lich_su(db, rid):
    return [
        dict(r)
        for r in db.execute(
            "SELECT * FROM revisions WHERE round_id=? ORDER BY version DESC", (rid,)
        )
    ]


def con_tra_soat(db, rid):
    return (
        db.execute(
            """SELECT 1 FROM appeals a JOIN cards c ON a.card_id=c.id
            WHERE c.round_id=? AND a.response IS NULL""",
            (rid,),
        ).fetchone()
        is not None
    )


def chot_vong(db, rid):
    db.execute("UPDATE rounds SET state='final' WHERE id=?", (rid,))


def chu_phieu(db, cid):
    return db.execute(
        """SELECT g.user_id,r.state FROM cards c JOIN registrations g ON g.id=c.registration_id
       JOIN rounds r ON r.id=c.round_id WHERE c.id=?""",
        (cid,),
    ).fetchone()


def gui_yeu_cau(db, cid, message):
    return db.execute("INSERT INTO appeals(card_id,message) VALUES(?,?)", (cid, message)).lastrowid


def ds_yeu_cau(db, la_btc, uid):
    return [
        dict(r)
        for r in db.execute(
            """SELECT p.*, c.round_id FROM appeals p
          JOIN cards c ON c.id=p.card_id JOIN registrations g ON c.registration_id=g.id
          WHERE ? OR g.user_id=? ORDER BY p.id DESC""",
            (la_btc, uid),
        )
    ]


def phan_hoi(db, aid, uid, message):
    return db.execute(
        "UPDATE appeals SET reviewer=?,response=? WHERE id=? AND response IS NULL",
        (uid, message, aid),
    ).rowcount
