"""Truy vấn giải, nội dung và đăng ký. Giao dịch do dependency quản lý."""

from app.db import ROUND_SELECT


def danh_muc(db):
    return {
        "competitions": [
            dict(r) for r in db.execute("SELECT * FROM competitions ORDER BY id DESC")
        ],
        "events": [dict(r) for r in db.execute("SELECT * FROM events")],
        "rounds": [dict(r) for r in db.execute(ROUND_SELECT + " ORDER BY c.id DESC,r.id")],
    }


def tao_giai(db, name):
    return db.execute("INSERT INTO competitions(name,source) VALUES(?,'local')", (name,)).lastrowid


def giai_noi_bo(db, cid):
    return db.execute("SELECT 1 FROM competitions WHERE id=? AND source='local'", (cid,)).fetchone()


def them_noi_dung(db, cid, code):
    return db.execute("INSERT INTO events(competition_id,code) VALUES(?,?)", (cid, code)).lastrowid


def noi_dung_noi_bo(db, eid):
    return db.execute(
        """SELECT 1 FROM events e JOIN competitions c ON c.id=e.competition_id
        WHERE e.id=? AND c.source='local'""",
        (eid,),
    ).fetchone()


def tao_vong(db, eid, name, visibility):
    return db.execute(
        """INSERT INTO rounds(event_id,name,state,visibility)
        VALUES(?,?,'draft',?)""",
        (eid, name, visibility),
    ).lastrowid


def da_dong_dang_ky(db, eid):
    return db.execute("SELECT 1 FROM rounds WHERE event_id=? AND state!='draft'", (eid,)).fetchone()


def tao_don(db, eid, uid):
    return db.execute(
        "INSERT INTO registrations(event_id,user_id) VALUES(?,?)", (eid, uid)
    ).lastrowid


def danh_sach_don(db, la_btc, uid, eid):
    return [
        dict(r)
        for r in db.execute(
            """SELECT g.*,a.name FROM registrations g
        JOIN accounts a ON a.id=g.user_id JOIN events e ON g.event_id=e.id
        JOIN competitions c ON e.competition_id=c.id
        WHERE c.source='local' AND (? OR g.user_id=?) AND (? IS NULL OR e.id=?)""",
            (la_btc, uid, eid, eid),
        )
    ]


def lay_don(db, rid):
    return db.execute("SELECT * FROM registrations WHERE id=?", (rid,)).fetchone()


def duyet_don(db, rid, approved):
    db.execute("UPDATE registrations SET approved=? WHERE id=?", (approved, rid))


def rut_don(db, rid):
    db.execute("DELETE FROM registrations WHERE id=?", (rid,))


def da_duyet(db, eid):
    return {
        r[0]
        for r in db.execute("SELECT id FROM registrations WHERE event_id=? AND approved=1", (eid,))
    }


def mo_vong(db, rid, eid, ids):
    db.executemany(
        "INSERT INTO cards(registration_id,round_id,event_id) VALUES(?,?,?)",
        [(i, rid, eid) for i in ids],
    )
    db.execute("UPDATE rounds SET state='live' WHERE id=?", (rid,))
