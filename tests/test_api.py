import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.db import database
from app.main import create_app


def auth(c, username="admin"):
    r = c.post("/api/auth/login", json={"username": username, "password": "test-only"})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "test.db", admin_password="test-only")) as c:
        yield c


def test_archive(client):
    c = client
    # import_archive đối chiếu từng phiếu sau khi ghi, cả hạng và thành tích.
    archive = [r for r in c.get("/api/catalog").json()["rounds"] if r["source"] == "archive"]
    assert len(archive) == 27
    cards = []
    for r in archive:
        rows = c.get(f"/api/rounds/{r['id']}/rankings").json()["rows"]
        cards.extend(rows)
        assert all(x["rank"] for x in rows)
    assert len(cards) == 1807
    assert len({x["name"] for x in cards}) == 244
    assert all(x["name"].startswith("Thí sinh VN") for x in cards)
    assert sum(len(x["times"]) for x in cards) == 8366
    with database(c.app.state.path) as db:
        assert (
            db.execute(
                "SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchone()[0]
            == 9
        )
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert (
        c.post(
            "/api/rounds/1/cards/1/attempts", headers=auth(c), json={"version": 0, "raw_cs": 100}
        ).status_code
        == 409
    )


def test_login_and_logout(client):
    c = client
    assert c.post("/api/demo").status_code == 401
    h = auth(c)
    assert c.post("/api/auth/logout", headers=h).status_code == 200
    assert c.post("/api/demo", headers=h).status_code == 401
    assert (
        c.post(
            "/api/auth/register",
            json={"name": "A", "username": "abc", "password": "test-only", "role": "organizer"},
        ).status_code
        == 422
    )


def test_loi_tieng_viet(client):
    r = client.post(
        "/api/auth/register", json={"name": "Hà", "username": "minh", "password": "ngan!"}
    )
    assert r.status_code == 422
    assert "Vui lòng kiểm tra trường password" in r.json()["detail"][0]["msg"]
    assert "ngan!" not in r.text


def test_chuyen_nhan_mau(tmp_path):
    from app.db import initialize

    path = tmp_path / "old.db"
    initialize(path, admin_password="test-only", seed=False)
    with database(path, write=True) as db:
        db.executemany(
            "INSERT INTO accounts(username,name,role) VALUES(?,?,'competitor')",
            [("@wca_VN001", "VN001"), ("user1", "VN002")],
        )
        db.executemany(
            "INSERT INTO competitions(name,source) VALUES('Vietnam Championship 2025',?)",
            [("archive",), ("local",)],
        )
    for _ in range(2):
        initialize(path)
    with database(path) as db:
        assert [r[0] for r in db.execute("SELECT name FROM accounts ORDER BY id")] == [
            "Ban tổ chức",
            "Thí sinh VN001",
            "VN002",
        ]
        assert [r[0] for r in db.execute("SELECT name FROM competitions ORDER BY id")] == [
            "Giải vô địch Rubik Việt Nam 2025",
            "Vietnam Championship 2025",
        ]


def test_lifecycle(client):
    c = client
    h = auth(c)
    body = {"name": "Phạm An", "username": "user1", "password": "test-only"}
    assert c.post("/api/auth/register", json=body).status_code == 201
    assert c.post("/api/auth/register", json=body).status_code == 409
    u = auth(c, "user1")
    assert c.post("/api/demo", headers=u).status_code == 403
    cid = c.post("/api/competitions", headers=h, json={"name": "Giải trường"}).json()["id"]
    eid = c.post(f"/api/competitions/{cid}/events", headers=h, json={"code": "666"}).json()["id"]
    rid = c.post(
        f"/api/events/{eid}/rounds", headers=h, json={"name": "Chung kết", "visibility": "after"}
    ).json()["id"]
    path = f"/api/rounds/{rid}"
    reg = f"/api/events/{eid}/registrations"
    g = c.post(reg, headers=u).json()["id"]
    assert c.delete(f"/api/registrations/{g}", headers=u).status_code == 200
    g = c.post(reg, headers=u).json()["id"]
    assert c.post(reg, headers=u).status_code == 409
    assert c.post(path + "/start", headers=h, json={"registration_ids": [g]}).status_code == 409
    assert c.put(f"/api/registrations/{g}", headers=h, json={"approved": True}).status_code == 200
    assert c.post(path + "/start", headers=h, json={"registration_ids": [g]}).status_code == 200
    assert c.get(path + "/rankings").status_code == 403
    assert c.get(path + "/stream").status_code == 403
    assert c.get(path + "/compare?before=0&after=0").status_code == 403
    assert c.get(path + "/chase?card_id=1&rival_id=2", headers=u).status_code == 403
    assert c.delete(f"/api/registrations/{g}", headers=u).status_code == 409
    assert c.get(path + "/my-card").status_code == 401
    assert c.get(path + "/my-card", headers=h).status_code == 404
    card = c.get(path + "/my-card", headers=u).json()["id"]
    assert card == c.get(path + "/rankings", headers=h).json()["rows"][0]["id"]
    assert c.get(f"{path}/cards/{card}/explanation", headers=u).status_code == 403
    other = {"name": "Hà Vy", "username": "user2", "password": "test-only"}
    assert c.post("/api/auth/register", json=other).status_code == 201
    other_headers = auth(c, "user2")
    assert c.get(path + "/my-card", headers=other_headers).status_code == 404
    assert (
        c.post(
            f"/api/cards/{card}/appeals", headers=other_headers, json={"message": "Kiểm tra điểm"}
        ).status_code
        == 403
    )
    entry = f"{path}/cards/{card}/attempts"
    assert c.post(entry, headers=u, json={"raw_cs": 700, "version": 0}).status_code == 403
    for i in range(3):
        assert c.post(entry, headers=h, json={"raw_cs": 700 + i, "version": i}).status_code == 201
    assert c.post(entry, headers=h, json={"raw_cs": 704, "version": 3}).status_code == 409
    assert c.get(path + "/my-card", headers=u).json() == {
        "id": card,
        "name": "Phạm An",
        "times": [700, 701, 702],
        "penalties": [0, 0, 0],
    }
    aid = c.post(
        f"/api/cards/{card}/appeals", headers=u, json={"message": "Kiểm tra lượt 3"}
    ).json()["id"]
    assert c.post(path + "/finalize", headers=h, json={"version": 3}).status_code == 409
    assert (
        c.put(f"/api/appeals/{aid}", headers=h, json={"message": "Đã kiểm tra"}).status_code == 200
    )
    assert c.post(path + "/finalize", headers=h, json={"version": 3}).status_code == 200
    assert c.get(path + "/rankings").json()["rows"][0]["score_cs"] == 701
    assert (
        c.put(
            entry + "/1", headers=h, json={"version": 3, "raw_cs": 700, "reason": "Sau chốt"}
        ).status_code
        == 409
    )


def test_replay(client):
    c = client
    h = auth(c)
    demo = c.post("/api/demo", headers=h).json()
    path = f"/api/rounds/{demo['round_id']}"
    entry = f"{path}/cards/{demo['card_id']}/attempts"
    assert c.get(path + "/chase", params=demo).json()["limit_cs"] == 681
    assert c.post(path + "/finalize", headers=h, json={"version": 79}).status_code == 409
    for bad in [
        {"raw_cs": 0},
        {"raw_cs": 1, "status": "DNF"},
        {"penalty_cs": 200, "raw_cs": 59800},
    ]:
        assert c.post(entry, headers=h, json={"version": 79, **bad}).status_code == 422
    assert c.post(entry, headers=h, json={"version": 79, "raw_cs": 681}).status_code == 201
    assert (
        c.put(
            entry + "/5", headers=h, json={"version": 80, "raw_cs": 685, "reason": "Sửa kết quả"}
        ).status_code
        == 200
    )
    assert len(c.get(path + "/compare?before=80&after=81").json()) == 2
    for v, rank in [(79, None), (80, 2), (81, 3)]:
        rows = c.get(path + f"/rankings?version={v}").json()["rows"]
        assert next(r["rank"] for r in rows if r["id"] == demo["card_id"]) == rank
    assert c.get(path + "/history").status_code == 401
    assert c.get(path + "/history", headers=h).json()[0]["reason"] == "Sửa kết quả"


def test_concurrent(client):
    c = client
    h = auth(c)
    d = c.post("/api/demo", headers=h).json()
    path = f"/api/rounds/{d['round_id']}/cards/{d['card_id']}/attempts"
    with ThreadPoolExecutor(2) as pool:
        statuses = list(
            pool.map(
                lambda x: c.post(path, headers=h, json={"version": 79, "raw_cs": x}).status_code,
                [681, 685],
            )
        )
    assert sorted(statuses) == [201, 409]


def test_rollback(client):
    dbpath = client.app.state.path
    with pytest.raises(sqlite3.IntegrityError), database(dbpath, write=True) as db:
        db.execute("UPDATE rounds SET version=10000")
        db.execute("UPDATE rounds SET state='invalid'")
    with database(dbpath) as db:
        assert db.execute("SELECT max(version) FROM rounds").fetchone()[0] < 10000


def test_restart_preserves_attempt(tmp_path):
    path = tmp_path / "persist.db"
    with TestClient(create_app(path, admin_password="test-only")) as c:
        h = auth(c)
        d = c.post("/api/demo", headers=h).json()
        url = f"/api/rounds/{d['round_id']}"
        entry = f"{url}/cards/{d['card_id']}/attempts"
        assert c.post(entry, headers=h, json={"version": 79, "raw_cs": 681}).status_code == 201
        before = c.get(url + "/rankings").json()
        assert before["version"] == 80
    with TestClient(create_app(path)) as reopened:
        assert reopened.get(url + "/rankings").json() == before
        assert len(reopened.get("/api/catalog").json()["rounds"]) == 29


def test_cutoff_replay(client):
    # Chọn phiếu có ít nhất 2 lượt để kiểm tra trước và sau lượt cuối.
    with database(client.app.state.path) as db:
        rid, cid, end = db.execute(
            """SELECT c.round_id,c.id,max(z.version) FROM cards c
               JOIN revisions z ON z.card_id=c.id WHERE c.cutoff=1
               GROUP BY c.id HAVING count(*)>=2 LIMIT 1"""
        ).fetchone()
    for v, status in [(end - 1, "pending"), (end, "cutoff")]:
        rows = client.get(f"/api/rounds/{rid}/rankings?version={v}").json()["rows"]
        assert next(r for r in rows if r["id"] == cid)["status"] == status


def test_giai_thich_theo_phien_ban(client):
    c = client
    h = auth(c)
    d = c.post("/api/demo", headers=h).json()
    url = f"/api/rounds/{d['round_id']}/cards/{d['card_id']}"
    assert (
        c.post(url + "/attempts", headers=h, json={"version": 79, "raw_cs": 681}).status_code == 201
    )
    assert (
        c.put(
            url + "/attempts/5",
            headers=h,
            json={"version": 80, "raw_cs": 685, "reason": "Xác minh phiếu"},
        ).status_code
        == 200
    )
    for v, rank, score in [(79, None, None), (80, 2, 601), (81, 3, 603)]:
        a = c.get(url + f"/explanation?version={v}").json()
        assert (a["rank"], a["score_cs"], a["version"]) == (rank, score, v)
    assert c.get(url + "/explanation?version=82").status_code == 404
    assert c.get(f"/api/rounds/{d['round_id']}/cards/0/explanation").status_code == 404


def test_chot_dong_thoi_voi_sua(client):
    c = client
    h = auth(c)
    d = c.post("/api/demo", headers=h).json()
    base = f"/api/rounds/{d['round_id']}"
    entry = base + f"/cards/{d['card_id']}/attempts"
    c.post(entry, headers=h, json={"version": 79, "raw_cs": 681}).raise_for_status()
    with ThreadPoolExecutor(2) as pool:
        chot = pool.submit(c.post, base + "/finalize", headers=h, json={"version": 80})
        sua = pool.submit(
            c.put,
            entry + "/5",
            headers=h,
            json={"version": 80, "raw_cs": 685, "reason": "Đối chiếu phiếu"},
        )
        assert sorted([chot.result().status_code, sua.result().status_code]) == [200, 409]
    board = c.get(base + "/rankings").json()
    assert (board["round"]["state"], board["version"]) == (
        ("final", 80) if chot.result().status_code == 200 else ("live", 81)
    )


def test_khong_gan_phieu_mau_theo_username_o_che_do_thuong(client):
    c = client
    c.post(
        "/api/auth/register",
        json={"username": "thisinh22", "name": "Thí sinh K", "password": "test-only"},
    ).raise_for_status()
    demo = c.post("/api/demo", headers=auth(c)).json()
    response = c.get(f"/api/rounds/{demo['round_id']}/my-card", headers=auth(c, "thisinh22"))
    assert response.status_code == 404


def test_sua_trung_khong_tang_phien_ban(client):
    c = client
    h = auth(c)
    d = c.post("/api/demo", headers=h).json()
    base = f"/api/rounds/{d['round_id']}"
    path = f"{base}/cards/{d['card_id']}/attempts"
    c.post(path, headers=h, json={"version": 79, "raw_cs": 685}).raise_for_status()
    body = {"version": 80, "raw_cs": 685, "reason": "Đối chiếu lại"}
    trung = c.put(path + "/5", headers=h, json=body)
    assert trung.status_code == 409 and "không thay đổi" in trung.json()["detail"]
    assert c.get(base + "/rankings").json()["version"] == 80
    assert len(c.get(base + "/history", headers=h).json()) == 80
    # Cùng 6,85 giây sau phạt, nhưng thông tin ghi trên phiếu đã đổi.
    sua = c.put(path + "/5", headers=h, json={**body, "raw_cs": 485, "penalty_cs": 200})
    assert sua.raise_for_status().json()["version"] == 81
    diff = c.get(base + "/compare?before=80&after=81").json()
    assert len(diff) == 1 and diff[0]["before"]["times"] == diff[0]["after"]["times"]
    assert diff[0]["after"]["penalties"][-1] == 200


def test_kieu_du_lieu_dang_ky_va_muc_phat(tmp_path):
    with TestClient(
        create_app(tmp_path / "kiemtra.db", admin_password="test-only", seed=False)
    ) as c:
        h = auth(c)
        body = {"username": "test1", "password": "test-only", "name": "Minh"}
        c.post("/api/auth/register", json=body).raise_for_status()
        thi_sinh = auth(c, "test1")
        giai = c.post("/api/competitions", headers=h, json={"name": "Giải lớp"}).json()["id"]
        mon = c.post(f"/api/competitions/{giai}/events", headers=h, json={"code": "333"}).json()[
            "id"
        ]
        vong = c.post(f"/api/events/{mon}/rounds", headers=h, json={"name": "Vòng 1"}).json()["id"]
        don = c.post(f"/api/events/{mon}/registrations", headers=thi_sinh).json()["id"]
        assert don == 1
        url = f"/api/registrations/{don}"
        for sai in ("yes", 1):
            assert c.put(url, headers=h, json={"approved": sai}).status_code == 422
        c.put(url, headers=h, json={"approved": True}).raise_for_status()
        base = f"/api/rounds/{vong}"
        for sai in (True, "1", 1.0, 0, -1):
            assert (
                c.post(base + "/start", headers=h, json={"registration_ids": [sai]}).status_code
                == 422
            )
        c.post(base + "/start", headers=h, json={"registration_ids": [don]}).raise_for_status()
        phieu = c.get(base + "/my-card", headers=thi_sinh).json()["id"]
        for sai in (False, 200.0):
            response = c.post(
                f"{base}/cards/{phieu}/attempts",
                headers=h,
                json={"version": 0, "raw_cs": 550, "penalty_cs": sai},
            )
            assert response.status_code == 422
        assert c.get(base + "/rankings").json()["version"] == 0


def test_moc_cong_phat_va_xem_lai_sau_khoi_dong(tmp_path):
    path = tmp_path / "cong_phat.db"
    with TestClient(create_app(path, admin_password="test-only")) as c:
        h = auth(c)
        d = c.post("/api/demo", headers=h).json()
        url = f"/api/rounds/{d['round_id']}"
        entry = f"{url}/cards/{d['card_id']}/attempts"
        assert c.get(url + "/chase", params=d).json()["limit_cs"] == 681
        c.post(
            entry, headers=h, json={"version": 79, "raw_cs": 481, "penalty_cs": 200}
        ).raise_for_status()
        sua = {"version": 80, "raw_cs": 482, "penalty_cs": 200, "reason": "Đối chiếu phiếu gốc"}
        c.put(entry + "/5", headers=h, json=sua).raise_for_status()

    with TestClient(create_app(path)) as c:
        for v, hang, diem in [(79, None, None), (80, 2, 601), (81, 3, 602)]:
            rows = c.get(url + "/rankings", params={"version": v}).json()["rows"]
            k = next(row for row in rows if row["id"] == d["card_id"])
            assert (k["rank"], k["score_cs"]) == (hang, diem)
            if v == 79:
                assert len(k["times"]) == 4
            else:
                assert (k["times"][-1], k["penalties"][-1]) == (681 if v == 80 else 682, 200)


def test_khong_giu_khoa_ghi_khi_bam_mat_khau(client, monkeypatch):
    from contextlib import closing

    from app.services import giai_dau

    # Một kết nối thứ hai phải lấy được khóa ghi ngay tại thời điểm tính scrypt.
    def kiem_tra_khoa(ham):
        def goi(*args):
            with closing(sqlite3.connect(client.app.state.path, timeout=0)) as other:
                other.execute("BEGIN IMMEDIATE")
                return ham(*args)

        return goi

    monkeypatch.setattr(giai_dau, "password_hash", kiem_tra_khoa(giai_dau.password_hash))
    monkeypatch.setattr(giai_dau, "verify", kiem_tra_khoa(giai_dau.verify))
    body = {"username": "test2", "password": "test-only", "name": "Hải"}
    client.post("/api/auth/register", json=body).raise_for_status()
    auth(client, "test2")


def test_tu_choi_ban_ghi_mat_khau_hong(client):
    with database(client.app.state.path, write=True) as db:
        db.execute("UPDATE accounts SET password_hash='sai-dinh-dang' WHERE username='admin'")
    res = client.post("/api/auth/login", json={"username": "admin", "password": "test-only"})
    assert res.status_code == 401


def test_doi_thong_tin_trong_khi_dang_nhap(client, monkeypatch):
    from app.services import giai_dau

    def thay_doi_tai_khoan(password, stored):
        with database(client.app.state.path, write=True) as db:
            db.execute("UPDATE accounts SET password_hash = NULL WHERE username='admin'")
        return True

    monkeypatch.setattr(giai_dau, "verify", thay_doi_tai_khoan)
    res = client.post("/api/auth/login", json={"username": "admin", "password": "test-only"})
    assert res.status_code == 401
    with database(client.app.state.path) as db:
        assert not db.execute("SELECT 1 FROM sessions").fetchone()
