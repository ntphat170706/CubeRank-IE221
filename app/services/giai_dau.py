"""Điều phối tài khoản, đăng ký dự thi và mở vòng."""

import secrets
import time

from fastapi import HTTPException

from app.db import database, password_hash, token_hash, verify
from app.models.the_thuc import EVENTS
from app.models.vong_thi import VongThi
from app.repositories import giai_dau as kho
from app.repositories import ket_qua
from app.repositories import tai_khoan as tk


def register(body, path):
    digest = password_hash(body.password)
    with database(path, write=True) as db:
        uid = tk.dang_ky(db, body.username, body.name, digest)
    return {"id": uid, "name": body.name, "role": "competitor"}


def login(body, path):
    # Không giữ khóa ghi khi scrypt kiểm tra mật khẩu.
    with database(path) as db:
        user = tk.tim_nguoi_dung(db, body.username)
    if not user or not verify(body.password, user["password_hash"]):
        raise HTTPException(401, "Thông tin đăng nhập không đúng")
    token = secrets.token_urlsafe(32)
    with database(path, write=True) as db:
        if tk.tim_nguoi_dung(db, body.username) != user:
            raise HTTPException(401, "Thông tin tài khoản đã thay đổi, vui lòng đăng nhập lại")
        tk.tao_phien(db, token_hash(token), user["id"], int(time.time()))
    return {
        "access_token": token,
        "token_type": "bearer",
        "name": user["name"],
        "role": user["role"],
        "id": user["id"],
    }


def logout(db, user):
    tk.dong_phien(db, user["digest"])
    return {"ok": True}


def catalog(db):
    return {"formats": EVENTS, **kho.danh_muc(db)}


def new_competition(body, db):
    return {"id": kho.tao_giai(db, body.name)}


def add_event(competition_id, body, db):
    if body.code not in EVENTS:
        raise HTTPException(422, "Chọn mã nội dung trong /api/catalog")
    if not kho.giai_noi_bo(db, competition_id):
        raise HTTPException(404, "Chỉ thêm nội dung vào giải nội bộ")
    return {"id": kho.them_noi_dung(db, competition_id, body.code)}


def local_event(db, event_id):
    if not kho.noi_dung_noi_bo(db, event_id):
        raise HTTPException(404, "Không tìm thấy nội dung của giải nội bộ")


def new_round(event_id, body, db):
    local_event(db, event_id)
    return {"id": kho.tao_vong(db, event_id, body.name, body.visibility)}


def sign_up(event_id, db, user):
    local_event(db, event_id)
    if user["role"] != "competitor":
        raise HTTPException(403, "Cần tài khoản thí sinh")
    if kho.da_dong_dang_ky(db, event_id):
        raise HTTPException(409, "Đăng ký đã đóng")
    return {"id": kho.tao_don(db, event_id, user["id"])}


def registrations(db, user, event_id):
    return kho.danh_sach_don(db, user["role"] == "organizer", user["id"], event_id)


def editable_registration(db, rid):
    item = kho.lay_don(db, rid)
    if not item:
        raise HTTPException(404, "Không tìm thấy đăng ký")
    if kho.da_dong_dang_ky(db, item["event_id"]):
        raise HTTPException(409, "Danh sách đã chốt")
    return item


def approve(rid, body, db):
    editable_registration(db, rid)
    kho.duyet_don(db, rid, body.approved)
    return {"id": rid, "approved": body.approved}


def withdraw(rid, db, user):
    if editable_registration(db, rid)["user_id"] != user["id"]:
        raise HTTPException(403, "Chỉ được hủy đăng ký của mình")
    kho.rut_don(db, rid)
    return {"withdrawn": rid}


def start(rid, body, db):
    rnd = ket_qua.vong_thi(db, rid)
    if not rnd:
        raise HTTPException(404, "Không tìm thấy vòng thi")
    ids = body.registration_ids
    try:
        VongThi.tu_ban_ghi(rnd).kiem_tra_mo(ids, kho.da_duyet(db, rnd["event_id"]))
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    kho.mo_vong(db, rid, rnd["event_id"], ids)
    return {"round_id": rid, "state": "live", "count": len(ids)}
