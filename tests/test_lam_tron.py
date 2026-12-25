"""Đo ảnh hưởng của phép lấy phần nguyên trên dữ liệu Vietnam Championship 2025."""

from collections import defaultdict
from unittest.mock import patch

from app.engine.xep_hang import BoXepHang
from app.models.the_thuc import EVENTS, FORMATS, LuotThi, PhieuThi
from app.seed import records


def test_anh_huong_lam_tron():
    cac_vong = defaultdict(list)
    hang_wca = {}
    for ma, (dong, luot) in enumerate(records(), 1):
        vong = (dong["event"], dong["round"])
        the_thuc = FORMATS[EVENTS[vong[0]][1]]
        phieu = PhieuThi(
            ma, dong["person"], tuple(LuotThi(t) for t in luot), len(luot) < the_thuc.so_luot
        )
        cac_vong[vong].append(phieu)
        hang_wca[ma] = int(dong["rank"])

    hop_le = doi_diem = doi_hang = 0
    vong_doi_hang = set()
    for vong, phieu in cac_vong.items():
        ma_the_thuc = EVENTS[vong[0]][1]
        bo_xep_hang = BoXepHang(FORMATS[ma_the_thuc])
        dung = bo_xep_hang.xep_hang(phieu)
        for kq in dung:
            assert kq.thu_hang == hang_wca[kq.phieu.ma_phieu]
        if ma_the_thuc == "bo3":
            continue

        # Chỉ thay công thức làm tròn trong lần chấm thứ hai, giữ nguyên cách xét đồng hạng.
        with patch("app.models.the_thuc.trung_binh_ba_luot", lambda times: sum(times) // 3):
            cat = {r.phieu.ma_phieu: r for r in bo_xep_hang.xep_hang(phieu)}
        for kq in dung:
            khac = cat[kq.phieu.ma_phieu]
            if kq.trang_thai == "complete":
                hop_le += 1
                doi_diem += kq.thanh_tich != khac.thanh_tich
            if kq.thu_hang != khac.thu_hang:
                doi_hang += 1
                vong_doi_hang.add(vong)
            if vong == ("333", "1") and kq.phieu.ten_thi_sinh in ("VN165", "VN207"):
                print(
                    f"{kq.phieu.ten_thi_sinh} | WCA: {kq.thanh_tich} cs (#{kq.thu_hang})"
                    f" | floor: {khac.thanh_tich} cs (#{khac.thu_hang})"
                )
    print(f"Changed averages: {doi_diem}/{hop_le} | Changed ranks: {doi_hang}/{len(hang_wca)}")
    print(f"Affected rounds: {len(vong_doi_hang)}/{len(cac_vong)}")
    assert (len(hang_wca), len(cac_vong)) == (1807, 27)
    assert (hop_le, doi_diem, doi_hang, len(vong_doi_hang)) == (1612, 520, 62, 9)
