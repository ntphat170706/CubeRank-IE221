"""Nghiệp vụ phiếu điểm. Controller mở một giao dịch cho toàn bộ thao tác."""

from fastapi import HTTPException

from app.db import read_cards
from app.engine.giai_thich import giai_thich
from app.engine.phan_tich import PhanTichLuotCuoi
from app.engine.xep_hang import BoXepHang
from app.models.the_thuc import DNF, DNS, EVENTS, FORMATS, LuotThi, TrungBinhLoaiBien5
from app.models.vong_thi import VongThi, YeuCauTraSoat
from app.repositories import ket_qua as kho


def get_round(db, rid):
    row = kho.vong_thi(db, rid)
    if not row:
        raise HTTPException(404, "Không tìm thấy vòng thi")
    return dict(row)


def check_view(rnd, admin):
    if not VongThi.tu_ban_ghi(rnd).duoc_xem(admin):
        raise HTTPException(403, "Vòng này chưa công bố")


def check_write(rnd, version):
    try:
        VongThi.tu_ban_ghi(rnd).kiem_tra_ghi(version)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


def doc_vong(db, rid, version, admin):
    rnd = get_round(db, rid)
    check_view(rnd, admin)
    current = rnd["version"]
    version = current if version is None else version
    if not 0 <= version <= current:
        raise HTTPException(404, "Không có phiên bản này")
    title, code = EVENTS[rnd["code"]]
    fmt = FORMATS[code]
    cards = read_cards(db, rid, version)
    return rnd, version, title, code, fmt, cards


def explanation(db, rid, cid, version, admin):
    _, version, _, code, fmt, cards = doc_vong(db, rid, version, admin)
    bang = BoXepHang(fmt).xep_hang(cards)
    for kq in bang:
        if kq.phieu.ma_phieu == cid:
            return {"version": version, **giai_thich(kq, bang, code, fmt.so_luot)}
    raise HTTPException(404, "Không tìm thấy phiếu trong vòng thi")


def board(db, rid, version, admin):
    rnd, version, title, code, fmt, cards = doc_vong(db, rid, version, admin)
    current = rnd["version"]
    rows = []
    for result in BoXepHang(fmt).xep_hang(cards):
        card = result.phieu
        rows.append(
            {
                "id": card.ma_phieu,
                "name": card.ten_thi_sinh,
                "rank": result.thu_hang,
                "status": result.trang_thai,
                "best_cs": result.nhanh_nhat,
                "score_cs": result.thanh_tich,
                "times": [a.thoi_gian_sau_phat for a in card.cac_luot],
                "penalties": [a.muc_phat for a in card.cac_luot],
            }
        )
    return {
        "round": rnd,
        "title": title,
        "format": code,
        "size": fmt.so_luot,
        "version": version,
        "current": version == current,
        "rows": rows,
    }


def compare(db, rid, before, after, admin):
    """Cùng danh sách phiếu, nhưng thứ tự các dòng có thể thay đổi sau khi sửa."""
    truoc = board(db, rid, before, admin)
    sau = board(db, rid, after, admin)
    phieu_cu = {row["id"]: row for row in truoc["rows"]}
    return [
        {"before": phieu_cu[row["id"]], "after": row}
        for row in sau["rows"]
        if phieu_cu[row["id"]] != row
    ]


def phieu_ca_nhan(db, rid, user_id):
    """Xác định chủ phiếu bằng phiên đăng nhập. Không trả thứ hạng hay phiếu của người khác."""
    rnd = get_round(db, rid)
    row = kho.ma_phieu(db, rid, user_id)
    if not row:
        raise HTTPException(404, "Bạn chưa có phiếu trong vòng này")
    phieu = next(p for p in read_cards(db, rid, rnd["version"]) if p.ma_phieu == row["id"])
    return {
        "id": phieu.ma_phieu,
        "name": phieu.ten_thi_sinh,
        "times": [luot.thoi_gian_sau_phat for luot in phieu.cac_luot],
        "penalties": [luot.muc_phat for luot in phieu.cac_luot],
    }


def chase(db, rid, card_id, rival_id, version, admin):
    _, version, _, _, fmt, ds = doc_vong(db, rid, version, admin)
    if not isinstance(fmt, TrungBinhLoaiBien5):
        raise HTTPException(422, "Chỉ phân tích lượt cuối cho Ao5")
    cards = {c.ma_phieu: c for c in ds}
    if card_id not in cards or rival_id not in cards:
        raise HTTPException(404, "Phiếu không thuộc vòng này")
    try:
        return dict(
            version=version,
            **PhanTichLuotCuoi(fmt).tim_moc_vuot(cards[card_id], fmt.cham_phieu(cards[rival_id])),
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def record(db, rid, cid, body, actor, number=None):
    rnd = get_round(db, rid)
    check_write(rnd, body.version)
    card = next((c for c in read_cards(db, rid, rnd["version"]) if c.ma_phieu == cid), None)
    if card is None:
        raise HTTPException(404, "Không tìm thấy phiếu trong vòng thi")
    size = FORMATS[EVENTS[rnd["code"]][1]].so_luot
    sua_luot = number is not None
    reason = body.reason if sua_luot else ""
    try:
        number = card.xac_dinh_luot(size, number)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    raw = {"DNF": DNF, "DNS": DNS, "OK": body.raw_cs}[body.status]
    if sua_luot and card.cac_luot[number - 1] == LuotThi(raw, body.penalty_cs):
        raise HTTPException(409, "Kết quả lượt thi không thay đổi")
    version = body.version + 1
    kho.ghi_luot(db, rid, version, cid, number, raw, body.penalty_cs, actor, reason)
    return {"version": version, "card_id": cid, "attempt_no": number}


def finalize(db, rid, version):
    rnd = get_round(db, rid)
    check_write(rnd, version)
    fmt = FORMATS[EVENTS[rnd["code"]][1]]
    cards = read_cards(db, rid, version)
    try:
        VongThi.tu_ban_ghi(rnd).kiem_tra_chot(cards, fmt.so_luot, kho.con_tra_soat(db, rid))
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    kho.chot_vong(db, rid)
    return {"state": "final", "version": version}


def history(db, rid):
    get_round(db, rid)
    return kho.lich_su(db, rid)


def appeal(db, cid, uid, message):
    row = kho.chu_phieu(db, cid)
    if not row:
        raise HTTPException(403, "Chỉ được yêu cầu kiểm tra phiếu của mình")
    try:
        YeuCauTraSoat(row["user_id"], row["state"]).kiem_tra_gui(uid)
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"id": kho.gui_yeu_cau(db, cid, message)}


def appeals(db, admin, uid):
    return kho.ds_yeu_cau(db, admin, uid)


def resolve(db, aid, uid, message):
    if kho.phan_hoi(db, aid, uid, message) != 1:
        raise HTTPException(409, "Yêu cầu không còn mở")
    return {"id": aid, "response": message}
