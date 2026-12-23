"""Lưu tài khoản và phiên đăng nhập bằng mã băm."""


def dang_ky(db, username, name, digest):
    return db.execute(
        """INSERT INTO accounts(username,name,password_hash,role)
        VALUES(?,?,?,'competitor')""",
        (username, name, digest),
    ).lastrowid


def tim_nguoi_dung(db, username):
    return db.execute("SELECT * FROM accounts WHERE username=?", (username,)).fetchone()


def tao_phien(db, digest, uid, now):
    db.execute("DELETE FROM sessions WHERE expires<=?", (now,))
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (digest, uid, now + 28800))


def dong_phien(db, digest):
    db.execute("DELETE FROM sessions WHERE digest=?", (digest,))


def tim_phien(db, digest, now):
    return db.execute(
        """SELECT a.id,a.username,a.name,a.role,s.digest FROM accounts a
        JOIN sessions s ON s.user_id=a.id WHERE s.digest=? AND s.expires>?""",
        (digest, now),
    ).fetchone()
