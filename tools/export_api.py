"""Kết xuất đặc tả API từ FastAPI, không bao gồm tài khoản hoặc token."""

import json

from app.db import ROOT
from app.main import app

if __name__ == "__main__":
    spec = app.openapi()
    directory = ROOT / "docs"
    (directory / "openapi.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# Danh sách API",
        "",
        "| Phương thức | URL | Chức năng | Hàm xử lý |",
        "|---|---|---|---|",
    ]
    for path, actions in spec["paths"].items():
        for method, op in actions.items():
            name = op["operationId"].split("_api_")[0]
            lines.append(f"| {method.upper()} | `{path}` | {op['summary']} | `{name}` |")
    (directory / "api.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("API:", len(lines) - 4)
