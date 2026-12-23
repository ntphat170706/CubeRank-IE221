"""Xếp hạng theo thành tích rồi theo lượt tốt nhất. Hòa tuyệt đối dùng 1, 1, 3."""

from dataclasses import dataclass, replace
from math import inf

from app.models.the_thuc import KetQua, PhieuThi, TheThuc


@dataclass(frozen=True)
class BoXepHang:
    the_thuc: TheThuc

    @staticmethod
    def khoa_xep_hang(ket_qua: KetQua) -> tuple[float, float]:
        # DNF hoặc không qua cutoff đứng sau kết quả hợp lệ, xét tiếp best.
        return (
            ket_qua.thanh_tich if ket_qua.trang_thai == "complete" else inf,
            ket_qua.nhanh_nhat or inf,
        )

    def xep_hang(self, ds_phieu: list[PhieuThi]) -> list[KetQua]:
        ket_qua = [self.the_thuc.cham_phieu(c) for c in ds_phieu]
        cho_xep_hang = [r for r in ket_qua if r.trang_thai in ("pending", "absent")]
        da_xep_hang = sorted(
            (r for r in ket_qua if r.trang_thai not in ("pending", "absent")),
            key=self.khoa_xep_hang,
        )
        khoa_truoc = None
        thu_hang = 0
        for i, r in enumerate(da_xep_hang, 1):
            if self.khoa_xep_hang(r) != khoa_truoc:
                thu_hang = i
            da_xep_hang[i - 1] = replace(r, thu_hang=thu_hang)
            khoa_truoc = self.khoa_xep_hang(r)
        return da_xep_hang + cho_xep_hang
