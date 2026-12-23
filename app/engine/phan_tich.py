"""Tìm kiếm nhị phân dùng cùng quy tắc so sánh với bảng hạng."""

from dataclasses import dataclass, replace

from app.models.the_thuc import DNF, MAX_CS, KetQua, LuotThi, PhieuThi, TrungBinhLoaiBien5

from .xep_hang import BoXepHang


@dataclass(frozen=True)
class PhanTichLuotCuoi:
    the_thuc: TrungBinhLoaiBien5

    def tim_moc_vuot(self, phieu: PhieuThi, doi_thu: KetQua) -> dict:
        """Tìm lượt cuối chậm nhất vẫn vượt đối thủ, kể cả khi hoà Ao5."""
        if len(phieu.cac_luot) != 4 or phieu.dung_som or doi_thu.trang_thai != "complete":
            raise ValueError("Cần 4/5 lượt và đối thủ có Ao5 hợp lệ")

        def thu_luot_cuoi(cs):
            return self.the_thuc.cham_phieu(
                replace(phieu, cac_luot=phieu.cac_luot + (LuotThi(cs),))
            )

        # Điểm không thể tốt lên khi tăng thời gian lượt cuối.
        trai, phai, moc = 1, MAX_CS, None
        while trai <= phai:
            giua = (trai + phai) // 2
            if BoXepHang.khoa_xep_hang(thu_luot_cuoi(giua)) < BoXepHang.khoa_xep_hang(doi_thu):
                moc = giua
                trai = giua + 1
            else:
                phai = giua - 1
        return {
            "limit_cs": moc,
            "best_possible_cs": thu_luot_cuoi(1).thanh_tich,
            "worst_possible_cs": thu_luot_cuoi(DNF).thanh_tich,
            "wins_even_dnf": BoXepHang.khoa_xep_hang(thu_luot_cuoi(DNF))
            < BoXepHang.khoa_xep_hang(doi_thu),
            "rival_score_cs": doi_thu.thanh_tich,
            "rival_best_cs": doi_thu.nhanh_nhat,
        }
