"""Cấp kết nối theo yêu cầu và kiểm tra quyền từ phiên đăng nhập."""

import sqlite3
import time
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .db import database, token_hash
from .repositories.tai_khoan import tim_phien


def connection(request: Request):
    with database(request.app.state.path, write=request.method != "GET") as conn:
        yield conn


DB = Annotated[sqlite3.Connection, Depends(connection, scope="function")]
bearer = HTTPBearer(auto_error=False)


def identity(db: DB, auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if auth:
        row = tim_phien(db, token_hash(auth.credentials), int(time.time()))
        if row:
            return dict(row)
        raise HTTPException(401, "Phiên đã hết hạn hoặc không hợp lệ")


Viewer = Annotated[dict | None, Depends(identity)]


def require_user(user: Viewer):
    if not user:
        raise HTTPException(401, "Cần đăng nhập")
    return user


User = Annotated[dict, Depends(require_user)]


def organizer(user: User):
    if user["role"] != "organizer":
        raise HTTPException(403, "Chỉ ban tổ chức được phép thực hiện")
    return user


Admin = Annotated[dict, Depends(organizer)]
