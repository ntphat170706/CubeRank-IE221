"""Tạo một tài khoản thí sinh để thực hành trên máy cá nhân."""

import secrets
from pathlib import Path

from app.db import DEFAULT, database, initialize, password_hash, verify
from app.repositories.tai_khoan import dang_ky, tim_nguoi_dung


def tao_tai_khoan_mau(path: Path = DEFAULT) -> Path:
    initialize(path)
    file = path.with_suffix(".thisinh.txt")
    with database(path, write=True) as db:
        if file.exists():
            lines = file.read_text(encoding="utf-8").splitlines()
            if len(lines) == 2:
                user = tim_nguoi_dung(db, lines[0])
                if (
                    user
                    and user["role"] == "competitor"
                    and verify(lines[1], user["password_hash"])
                ):
                    return file
            raise ValueError("Tệp tài khoản mẫu không khớp với CSDL. Hãy đăng ký qua Swagger.")
        username = "thisinh_" + secrets.token_hex(4)
        password = secrets.token_urlsafe(12)
        dang_ky(db, username, "Nguyễn Minh Anh", password_hash(password))
        with file.open("x", encoding="utf-8") as target:
            target.write(f"{username}\n{password}\n")
    return file


if __name__ == "__main__":
    print("Tai khoan thi sinh cuc bo luu tai", tao_tai_khoan_mau())
