"""Giải thích đúng kết quả đã chấm, không tự tính điểm lần thứ hai."""

from app.models.the_thuc import KetQua


def giay(cs: int) -> str:
    return f"{cs // 100},{cs % 100:02d}"


def vi_tri(ket_qua: KetQua, bang: list[KetQua]) -> str:
    if ket_qua.thu_hang is None:
        return "Chưa xếp hạng."
    cung_diem = [
        r
        for r in bang
        if r.thu_hang
        and r.phieu.ma_phieu != ket_qua.phieu.ma_phieu
        and r.thanh_tich == ket_qua.thanh_tich
        and r.trang_thai == ket_qua.trang_thai
    ]
    hoa = next((r for r in cung_diem if r.thu_hang == ket_qua.thu_hang), None)
    if hoa:
        return f"Đồng hạng {ket_qua.thu_hang} với {hoa.phieu.ten_thi_sinh} do cùng thành tích và cùng kết quả lượt tốt nhất."
    if cung_diem and ket_qua.nhanh_nhat is not None:
        khac = min(cung_diem, key=lambda r: abs(r.thu_hang - ket_qua.thu_hang))
        if khac.nhanh_nhat is not None:
            vi_tri = "trên" if ket_qua.thu_hang < khac.thu_hang else "sau"
            return (
                f"Cùng thành tích với {khac.phieu.ten_thi_sinh}. Xếp {vi_tri} khi so lượt tốt nhất "
                f"({giay(ket_qua.nhanh_nhat)} giây so với {giay(khac.nhanh_nhat)} giây)."
            )
    return f"Hạng {ket_qua.thu_hang} · Có {ket_qua.thu_hang - 1} thí sinh xếp trên."


def giai_thich(kq: KetQua, bang: list[KetQua], ma: str, so_luot: int) -> dict:
    cac_luot = kq.phieu.cac_luot
    chon = kq.luot_duoc_tinh
    hoan_tat = kq.trang_thai == "complete"
    nhanh = min(
        range(1, len(cac_luot) + 1),
        key=lambda i: (
            cac_luot[i - 1].thoi_gian_sau_phat
            if cac_luot[i - 1].thoi_gian_sau_phat > 0
            else float("inf")
        ),
        default=None,
    )
    ds = []
    for i, luot in enumerate(cac_luot, 1):
        t = luot.thoi_gian_sau_phat
        if i in chon:
            ly_do = "Được tính"
        elif t < 0:
            ly_do = "Không hoàn thành" if t == -1 else "Không bắt đầu"
        elif not hoan_tat:
            ly_do = "Đã ghi nhận"
        elif ma == "ao5":
            ly_do = "Loại lượt nhanh nhất" if i == nhanh else "Loại lượt chậm nhất"
        else:
            ly_do = "Không chọn"
        ds.append(
            {
                "number": i,
                "value_cs": t,
                "penalty_cs": luot.muc_phat,
                "counted": i in chon,
                "reason": ly_do,
            }
        )
    if hoan_tat:
        so_hang = [giay(cac_luot[i - 1].thoi_gian_sau_phat) for i in chon]
        cong_thuc = "(" + " + ".join(so_hang) + ") ÷ 3" if len(chon) == 3 else "Lượt tốt nhất"
        phep_tinh = f"{cong_thuc} = {giay(kq.thanh_tich)} giây"
    else:
        phep_tinh = {
            "pending": f"Đã ghi {len(cac_luot)}/{so_luot} lượt. Cần thêm {so_luot - len(cac_luot)} lượt.",
            "absent": "Vắng thi trong tất cả các lượt.",
            "dnf": "DNF · Không đủ lượt hợp lệ để có thành tích.",
            "cutoff": "Dừng sớm ở vòng loại. Chỉ xét lượt tốt nhất.",
        }[kq.trang_thai]
    return {
        "id": kq.phieu.ma_phieu,
        "name": kq.phieu.ten_thi_sinh,
        "rank": kq.thu_hang,
        "status": kq.trang_thai,
        "format": ma,
        "score_cs": kq.thanh_tich,
        "best_cs": kq.nhanh_nhat,
        "attempts": ds,
        "calculation": phep_tinh,
        "ranking_reason": vi_tri(kq, bang),
    }
