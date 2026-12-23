"""Khởi động bằng python -m uvicorn app.main:app."""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .controllers import giai_dau as catalog
from .controllers import ket_qua as live
from .db import DEFAULT, ROOT, initialize


def create_app(path=DEFAULT, *, admin_password=None, seed=True, ma_k_mau=None):
    @asynccontextmanager
    async def lifespan(app):
        initialize(path, admin_password=admin_password, seed=seed)
        yield

    app = FastAPI(
        title="CubeRank Live",
        version="1.1",
        lifespan=lifespan,
        description="IE221 · Điểm thời gian dùng 1/100 giây. DNF = -1, DNS = -2. Đăng nhập và dán access_token vào Authorize.",
    )
    app.state.path = path
    app.state.ma_k_mau = ma_k_mau
    app.include_router(catalog.router)
    app.include_router(live.router)

    @app.exception_handler(RequestValidationError)
    async def du_lieu_khong_hop_le(request: Request, exc: RequestValidationError):
        # Không trả lại nội dung nhập sai, nhất là mật khẩu và thông tin tài khoản.
        loi = exc.errors()[0]
        truong = ".".join(str(x) for x in loi["loc"] if x not in ("body", "query", "path"))
        thong_bao = "Dữ liệu không hợp lệ"
        if truong:
            thong_bao = f"Vui lòng kiểm tra trường {truong}"
        elif loi["type"] == "value_error" and "error" in loi.get("ctx", {}):
            thong_bao = str(loi["ctx"]["error"])
        chi_tiet = {"loc": loi["loc"], "type": loi["type"], "msg": thong_bao}
        return JSONResponse(status_code=422, content={"detail": [chi_tiet]})

    @app.exception_handler(sqlite3.IntegrityError)
    async def conflict(request: Request, exc):
        return JSONResponse(
            status_code=409, content={"detail": "Dữ liệu bị trùng hoặc vi phạm liên kết."}
        )

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(ROOT / "web" / "index.html", headers={"Cache-Control": "no-cache"})

    app.mount("/static", StaticFiles(directory=ROOT / "web"), name="static")
    return app


app = create_app()
