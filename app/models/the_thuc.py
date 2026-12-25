"""Mô hình thuần Python. Tất cả thời gian đều là số nguyên 1/100 giây (cs)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import override

DNF, DNS = -1, -2
# Chỉ nhận lượt mới dưới 10 phút. Kho lưu trữ có cả single dài hơn.
MAX_CS = 59999


@dataclass(frozen=True)
class LuotThi:
    thoi_gian_goc: int
    muc_phat: int = 0

    def __post_init__(self):
        if self.thoi_gian_goc <= 0 and self.thoi_gian_goc not in (DNF, DNS):
            raise ValueError("Thời gian không hợp lệ")
        if self.muc_phat not in (0, 200) or (self.thoi_gian_goc < 0 and self.muc_phat):
            raise ValueError("Không thể cộng phạt cho lượt DNF/DNS")

    @property
    def thoi_gian_sau_phat(self) -> int:
        return self.thoi_gian_goc + self.muc_phat


@dataclass(frozen=True)
class PhieuThi:
    ma_phieu: int
    ten_thi_sinh: str
    cac_luot: tuple[LuotThi, ...]
    # Vòng loại có thể dừng sớm theo kết quả gốc của WCA.
    dung_som: bool = False

    def xac_dinh_luot(self, so_luot: int, sua_luot: int | None) -> int:
        """Chỉ thêm lượt kế tiếp hoặc sửa lượt đã tồn tại."""
        da_thi = len(self.cac_luot)
        if sua_luot is not None:
            if not 1 <= sua_luot <= da_thi:
                raise LookupError("Lượt cần sửa chưa tồn tại")
            return sua_luot
        if da_thi >= so_luot or self.dung_som:
            raise ValueError("Đã nhập đủ lượt")
        return da_thi + 1


@dataclass(frozen=True)
class KetQua:
    phieu: PhieuThi
    nhanh_nhat: int | None
    thanh_tich: int | None
    trang_thai: str
    thu_hang: int | None = None
    luot_duoc_tinh: tuple[int, ...] = ()


def trung_binh_ba_luot(thoi_gian: list[int]) -> int:
    """Tổng 3 số nguyên chia 3 chỉ dư 0, 1 hoặc 2. Làm tròn gần nhất."""
    return (sum(thoi_gian) + 1) // 3


class TheThuc(ABC):
    so_luot: int

    @abstractmethod
    def tinh_thanh_tich(self, hop_le: list[int]) -> tuple[int, slice]:
        """Trả về điểm và đoạn được tính trong danh sách hợp lệ đã xếp tăng."""

    def cham_phieu(self, phieu: PhieuThi) -> KetQua:
        if len(phieu.cac_luot) > self.so_luot:
            raise ValueError("Quá số lượt")
        # Ghép số thứ tự gốc để phân biệt cả những lượt có cùng thời gian.
        ds = sorted(
            (a.thoi_gian_sau_phat, i)
            for i, a in enumerate(phieu.cac_luot, 1)
            if a.thoi_gian_sau_phat > 0
        )
        hop_le = [t for t, _ in ds]
        nhanh_nhat = hop_le[0] if hop_le else None
        if phieu.dung_som:
            return KetQua(phieu, nhanh_nhat, None, "cutoff")
        if len(phieu.cac_luot) < self.so_luot:
            return KetQua(phieu, nhanh_nhat, None, "pending")
        if all(a.thoi_gian_goc == DNS for a in phieu.cac_luot):
            return KetQua(phieu, None, None, "absent")
        thanh_tich, doan = self.tinh_thanh_tich(hop_le)
        luot = tuple(sorted(i for _, i in ds[doan]))
        return KetQua(
            phieu,
            nhanh_nhat,
            thanh_tich,
            "dnf" if thanh_tich == DNF else "complete",
            luot_duoc_tinh=luot,
        )


class TrungBinhLoaiBien5(TheThuc):
    so_luot = 5

    @override
    def tinh_thanh_tich(self, hop_le: list[int]) -> tuple[int, slice]:
        # Một DNF/DNS đã chiếm chỗ lượt tệ nhất.
        if len(hop_le) < 4:
            return DNF, slice(0)
        doan = slice(1, 4)
        return trung_binh_ba_luot(hop_le[doan]), doan


class TrungBinh3(TheThuc):
    so_luot = 3

    @override
    def tinh_thanh_tich(self, hop_le: list[int]) -> tuple[int, slice]:
        return (trung_binh_ba_luot(hop_le), slice(3)) if len(hop_le) == 3 else (DNF, slice(0))


class TotNhat3(TheThuc):
    so_luot = 3

    @override
    def tinh_thanh_tich(self, hop_le: list[int]) -> tuple[int, slice]:
        return (hop_le[0], slice(1)) if hop_le else (DNF, slice(0))


FORMATS = {"ao5": TrungBinhLoaiBien5(), "mo3": TrungBinh3(), "bo3": TotNhat3()}
EVENTS = {
    "333": ("3×3", "ao5"),
    "222": ("2×2", "ao5"),
    "444": ("4×4", "ao5"),
    "555": ("5×5", "ao5"),
    "666": ("6×6", "mo3"),
    "777": ("7×7", "mo3"),
    "333bf": ("3×3 bịt mắt", "bo3"),
    "444bf": ("4×4 bịt mắt", "bo3"),
    "555bf": ("5×5 bịt mắt", "bo3"),
    "333oh": ("3×3 một tay", "ao5"),
    "minx": ("Megaminx", "ao5"),
    "pyram": ("Pyraminx", "ao5"),
    "skewb": ("Skewb", "ao5"),
    "clock": ("Clock", "ao5"),
    "sq1": ("Square-1", "ao5"),
}
