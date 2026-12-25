"""Khởi tạo dữ liệu, kiểm tra tài khoản demo và ranh giới MVC."""

import ast
import json
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.db import ROOT, database
from app.main import create_app
from Nhom22_Demo import tao_ban_cham
from tools.tao_tai_khoan_mau import tao_tai_khoan_mau


def test_tai_khoan_mau(tmp_path):
    p = tmp_path / "demo.db"
    file = tao_tai_khoan_mau(p)
    raw = file.read_text("utf8")
    assert tao_tai_khoan_mau(p).read_text("utf8") == raw
    with TestClient(create_app(p)) as c:
        for f, role in [(file, "competitor"), (p.with_suffix(".admin.txt"), "organizer")]:
            user, pwd = f.read_text("utf8").splitlines()
            response = c.post("/api/auth/login", json={"username": user, "password": pwd})
            assert response.json()["role"] == role


def test_ban_cham_tach_biet(tmp_path):
    with TestClient(tao_ban_cham(tmp_path)) as c:
        for user, password, role in [
            ("admin", "Rubik22-BTC", "organizer"),
            ("thisinh22", "Rubik22-TS", "competitor"),
        ]:
            data = c.post("/api/auth/login", json={"username": user, "password": password}).json()
            assert data["role"] == role
        board = c.get("/api/rounds/28/rankings").json()
        assert board["version"] == 79
        assert sum(len(row["times"]) for row in board["rows"]) == 79
        assert c.app.state.path == tmp_path / "nhom22.db"


def test_thi_sinh_k_tra_soat(tmp_path):
    with TestClient(tao_ban_cham(tmp_path)) as c:
        login = c.post("/api/auth/login", json={"username": "thisinh22", "password": "Rubik22-TS"})
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        rounds = c.get("/api/catalog").json()["rounds"]
        rid = next(r["id"] for r in rounds if r["source"] == "demo")
        url = f"/api/rounds/{rid}"
        rows = c.get(url + "/rankings").json()["rows"]
        phieu = c.get(url + "/my-card", headers=headers).json()
        assert phieu["name"] == "Thí sinh K"
        assert phieu["times"] == [503, 620, 490, 714]
        khac = next(r["id"] for r in rows if r["name"] == "Thí sinh F")
        for cid, expected in [(khac, 403), (phieu["id"], 201)]:
            res = c.post(
                f"/api/cards/{cid}/appeals",
                headers=headers,
                json={"message": "Kiểm tra lượt thứ tư"},
            )
            assert res.status_code == expected
        assert c.get("/api/appeals", headers=headers).json()[0]["card_id"] == phieu["id"]


def test_chuyen_luong_trong_mot_yeu_cau(tmp_path):
    # Mở ở luồng gọi, đọc ở luồng xử lý, sau đó đóng ở luồng gọi.
    with database(tmp_path / "doc.db") as db, ThreadPoolExecutor(max_workers=1) as pool:
        assert pool.submit(lambda: db.execute("PRAGMA foreign_keys").fetchone()[0]).result() == 1


def test_doc_bang_hang_dong_thoi(tmp_path):
    with TestClient(tao_ban_cham(tmp_path)) as c:
        rounds = c.get("/api/catalog").json()["rounds"]
        rid = next(r["id"] for r in rounds if r["source"] == "demo")
        url = f"/api/rounds/{rid}/rankings"
        expected = c.get(url).json()
        assert expected["version"] == 79 and len(expected["rows"]) == 16
        with ThreadPoolExecutor(max_workers=2) as pool:
            for response in pool.map(c.get, [url] * 40):
                assert response.status_code == 200
                assert response.json() == expected


def test_ranh_gioi_sql():
    for directory in ("controllers", "services", "models", "engine"):
        for file in (ROOT / "app" / directory).glob("*.py"):
            tree = ast.parse(file.read_text("utf8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute):
                    assert node.attr not in {"execute", "executemany", "executescript"}, file


def test_dac_ta_dong_bo():
    spec = json.loads((ROOT / "docs" / "openapi.json").read_text("utf8"))
    assert create_app().openapi() == spec
    assert sum(map(len, spec["paths"].values())) == 26


def test_dinh_dang_phan_hoi():
    spec = create_app().openapi()
    for path, methods in spec["paths"].items():
        for op in methods.values():
            responses = op["responses"]
            content = (responses.get("200") or responses["201"])["content"]
            if path.endswith("/stream"):
                assert set(content) == {"text/event-stream"}
                continue
            schema = content["application/json"]["schema"]
            model = schema.get("items", schema)["$ref"].split("/")[-1]
            assert spec["components"]["schemas"][model]["properties"], path


def test_tao_lai_demo_giu_chu_phieu(tmp_path):
    with TestClient(tao_ban_cham(tmp_path)) as c:

        def phien(username, password):
            res = c.post("/api/auth/login", json={"username": username, "password": password})
            return {"Authorization": "Bearer " + res.json()["access_token"]}

        btc = phien("admin", "Rubik22-BTC")
        thi_sinh = phien("thisinh22", "Rubik22-TS")
        vong_dau = next(
            v["id"] for v in c.get("/api/catalog").json()["rounds"] if v["source"] == "demo"
        )
        url = f"/api/rounds/{vong_dau}/my-card"
        goc = c.get(url, headers=thi_sinh).json()
        ma_phieu = {goc["id"]}
        for _ in range(2):
            copy = c.post("/api/demo", headers=btc).raise_for_status().json()
            base = f"/api/rounds/{copy['round_id']}"
            phieu = c.get(base + "/my-card", headers=thi_sinh).raise_for_status().json()
            assert phieu["id"] == copy["card_id"] and phieu["id"] not in ma_phieu
            assert phieu["name"] == "Thí sinh K" and phieu["times"] == goc["times"]
            ma_phieu.add(phieu["id"])
            c.post(
                f"{base}/cards/{phieu['id']}/attempts",
                headers=btc,
                json={"version": 79, "raw_cs": 681},
            ).raise_for_status()
            assert c.get(base + "/my-card", headers=thi_sinh).json()["times"][-1] == 681
            assert c.get(url, headers=thi_sinh).json() == goc


def test_dac_ta_loi_theo_quyen_va_trang_thai():
    paths = create_app().openapi()["paths"]
    ghi = paths["/api/rounds/{rid}/cards/{cid}/attempts"]["post"]["responses"]
    assert set(ghi) == {"201", "401", "403", "404", "409", "422"}
    for ma in ("401", "403", "404", "409"):
        assert ghi[ma]["content"]["application/json"]["schema"]["$ref"].endswith("/LoiAPI")
    xem = paths["/api/rounds/{rid}/stream"]["get"]["responses"]
    assert {"403", "404"} <= xem.keys() and "401" not in xem
    assert "text/event-stream" in xem["200"]["content"]


def test_quyen_khach_trong_openapi():
    paths = create_app().openapi()["paths"]
    for duong_dan in ("rankings", "chase", "compare", "cards/{cid}/explanation"):
        quyen = paths["/api/rounds/{rid}/" + duong_dan]["get"]["security"]
        assert {} in quyen and {"HTTPBearer": []} in quyen
    for duong_dan in ("my-card", "history"):
        assert paths["/api/rounds/{rid}/" + duong_dan]["get"]["security"] == [{"HTTPBearer": []}]
