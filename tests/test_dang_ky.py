"""Kiểm tra định danh đơn và thao tác duyệt từ danh sách cũ."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.db import ROOT, database, initialize
from app.main import create_app


@pytest.fixture
def giai(tmp_path):
    with TestClient(create_app(tmp_path / "giai.db", seed=False, admin_password="test-only")) as c:

        def phien(ten):
            data = {"username": ten, "password": "test-only"}
            if ten != "admin":
                c.post("/api/auth/register", json={**data, "name": ten}).raise_for_status()
            token = c.post("/api/auth/login", json=data).raise_for_status().json()["access_token"]
            return {"Authorization": "Bearer " + token}

        btc = phien("admin")
        cid = (
            c.post("/api/competitions", headers=btc, json={"name": "Giải trường"})
            .raise_for_status()
            .json()["id"]
        )
        events = [
            c.post(f"/api/competitions/{cid}/events", headers=btc, json={"code": code})
            .raise_for_status()
            .json()["id"]
            for code in ("333", "444")
        ]
        yield c, btc, events, phien


@pytest.mark.parametrize("cung_noi_dung", [True, False])
def test_khong_duyet_nham_don_da_rut(giai, cung_noi_dung):
    c, btc, (e1, e2), phien = giai
    an, binh = phien("an01"), phien("binh")
    cu = c.post(f"/api/events/{e1}/registrations", headers=an).raise_for_status().json()["id"]
    url = f"/api/registrations/{cu}"
    c.delete(url, headers=an).raise_for_status()
    event = e1 if cung_noi_dung else e2
    moi = c.post(f"/api/events/{event}/registrations", headers=binh).raise_for_status().json()["id"]

    assert c.put(url, headers=btc, json={"approved": True}).status_code == 404
    assert moi != cu
    [don] = c.get("/api/registrations", headers=btc).raise_for_status().json()
    assert don["id"] == moi and not don["approved"]
    c.put(f"/api/registrations/{moi}", headers=btc, json={"approved": True}).raise_for_status()


def test_nang_cap_giu_phieu_va_khong_tai_su_dung_ma(tmp_path):
    path = tmp_path / "cu.db"
    schema = (ROOT / "app/schema.sql").read_text("utf-8").replace(" AUTOINCREMENT", "")
    with database(path) as db:
        db.executescript(schema)
        db.executescript("""
            INSERT INTO accounts(id, username, name, role)
            VALUES(1, 'admin', 'BTC', 'organizer'), (2, 'an01', 'An', 'competitor');
            INSERT INTO competitions VALUES(1, 'Giải trường', 'local');
            INSERT INTO events VALUES(1, 1, '333'), (2, 1, '444');
            INSERT INTO rounds VALUES(1, 1, 'Vòng 1', 'live', 'public', 1);
            INSERT INTO registrations VALUES(7, 1, 2, 1), (9, 2, 2, 0);
            INSERT INTO cards VALUES(3, 1, 7, 1, 0);
            INSERT INTO revisions(round_id,version,card_id,attempt_no,raw_cs) VALUES(1,1,3,1,732);
            CREATE INDEX by_user ON registrations(user_id);
        """)
    initialize(path)
    with database(path, write=True) as db:
        db.execute("DELETE FROM registrations WHERE id=9")
    initialize(path)
    with database(path, write=True) as db:
        moi = db.execute("INSERT INTO registrations(event_id,user_id) VALUES(2,2)").lastrowid
        assert moi > 9
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT 1 FROM sqlite_master WHERE name='by_user'").fetchone()
        row = db.execute("""
            SELECT g.id,g.approved,c.id,r.raw_cs FROM registrations g
            JOIN cards c ON c.registration_id=g.id JOIN revisions r ON r.card_id=c.id
        """).fetchone()
        assert tuple(row) == (7, 1, 3, 732)


def test_nang_cap_loi_khoa_ngoai_khoi_phuc_bang_cu(tmp_path):
    path = tmp_path / "loi.db"
    schema = (ROOT / "app/schema.sql").read_text("utf-8").replace(" AUTOINCREMENT", "")
    with database(path) as db:
        db.executescript(schema)
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("INSERT INTO registrations VALUES(7, 1, 2, 0)")
    with pytest.raises(sqlite3.IntegrityError, match="khóa ngoại"):
        initialize(path)
    with database(path) as db:
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        ddl = db.execute("SELECT sql FROM sqlite_master WHERE name='registrations'").fetchone()[0]
        assert "AUTOINCREMENT" not in ddl
        assert tuple(db.execute("SELECT * FROM registrations").fetchone()) == (7, 1, 2, 0)
        assert not db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='registrations_new'"
        ).fetchone()


def test_duyet_va_mo_vong_khong_ep_kieu(giai):
    c, btc, (event, _), phien = giai
    rid = (
        c.post(f"/api/events/{event}/rounds", headers=btc, json={"name": "Vòng một"})
        .raise_for_status()
        .json()["id"]
    )
    ma = (
        c.post(f"/api/events/{event}/registrations", headers=phien("an01"))
        .raise_for_status()
        .json()["id"]
    )
    assert ma == 1  # True có thể bị ép kiểu thành mã 1.
    url = f"/api/registrations/{ma}"
    for sai in ["yes", "false", 1, 0]:
        assert c.put(url, headers=btc, json={"approved": sai}).status_code == 422
    [don] = c.get("/api/registrations", headers=btc).raise_for_status().json()
    assert not don["approved"]
    c.put(url, headers=btc, json={"approved": True}).raise_for_status()

    def mo_vong(value):
        return c.post(f"/api/rounds/{rid}/start", headers=btc, json={"registration_ids": [value]})

    for sai in [True, 1.0, "1", 0, -1]:
        assert mo_vong(sai).status_code == 422
    assert c.get("/api/catalog").json()["rounds"][0]["state"] == "draft"
    assert mo_vong(ma).status_code == 200
