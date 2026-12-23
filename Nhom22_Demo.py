"""Minh họa trên máy cá nhân. Mỗi lần chạy có một CSDL tạm và hai tài khoản mẫu."""

from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from app.db import database, initialize, password_hash
from app.main import create_app


def tao_ban_cham(thu_muc_tam):
    du_lieu = Path(thu_muc_tam) / "nhom22.db"
    if du_lieu.exists():
        raise FileExistsError(du_lieu)
    initialize(du_lieu, admin_password="Rubik22-BTC")
    with database(du_lieu, write=True) as db:
        # Chỉ cấp quyền đăng nhập cho K trong bản sao tạm của trận chung kết.
        so_dong = db.execute(
            """UPDATE accounts SET username=?, password_hash=?
            WHERE username='@demo_K' AND role='competitor' AND password_hash IS NULL""",
            ("thisinh22", password_hash("Rubik22-TS")),
        ).rowcount
        if so_dong != 1:
            raise RuntimeError("Không tìm thấy thí sinh K trong bản minh họa")
    return create_app(du_lieu)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="nhom22_") as tam:
        print("Demo only: admin / Rubik22-BTC  |  thisinh22 / Rubik22-TS")
        uvicorn.run(tao_ban_cham(tam), host="127.0.0.1", port=8222)
