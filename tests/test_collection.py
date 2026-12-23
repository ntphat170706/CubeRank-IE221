"""Phát các HTTP request mô tả trong Collection vào SQLite tạm.

Không chạy mã JavaScript trong Postman. Các biến được đọc từ cấu trúc phản hồi.
"""

import json
import re

from fastapi.testclient import TestClient

from app.db import ROOT
from app.main import create_app


def test_postman_requests(tmp_path):
    collection = json.loads((ROOT / "docs" / "CubeRank.postman_collection.json").read_text("utf-8"))
    ctx = {"baseUrl": "/api", "adminPassword": "temporary_123", "run": "sv123"}

    def expand(text):
        return re.sub(r"\{\{(\w+)\}\}", lambda m: str(ctx[m[1]]), text)

    app = create_app(tmp_path / "collection.db", admin_password=ctx["adminPassword"])
    with TestClient(app) as client:
        for item in collection["item"]:
            req = item["request"]
            headers = {h["key"]: expand(h["value"]) for h in req["header"]}
            raw = req.get("body", {}).get("raw")
            r = client.request(
                req["method"],
                expand(req["url"]["raw"]),
                headers=headers,
                json=json.loads(expand(raw)) if raw else None,
            )
            script = next(e["script"]["exec"] for e in item["event"] if e["listen"] == "test")
            expected = int(re.search(r"status\((\d+)\)", script[0])[1])
            assert r.status_code == expected, (item["name"], r.text)
            if req["url"]["raw"].endswith("/demo"):
                ctx.update(r.json())
            for line in script[1:]:
                pair = re.search(r'set\("(\w+)", pm.response.json\(\)\.(.+)\);', line)
                if pair:
                    ctx[pair[1]] = (
                        r.json()["rows"][0]["id"] if pair[2] == "rows[0].id" else r.json()[pair[2]]
                    )
        assert len(collection["item"]) == 34
