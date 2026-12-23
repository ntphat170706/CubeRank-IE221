"""Trạng thái vòng và điều kiện mở, ghi, chốt, tra soát."""

from dataclasses import dataclass

from .the_thuc import PhieuThi


@dataclass(frozen=True)
class VongThi:
    trang_thai: str
    phien_ban: int
    cong_khai: bool
    luu_tru: bool

    @classmethod
    def tu_ban_ghi(cls, row):
        return cls(
            row["state"], row["version"], row["visibility"] == "public", row["source"] == "archive"
        )

    def duoc_xem(self, la_btc: bool) -> bool:
        return (
            la_btc or self.trang_thai == "final" or (self.trang_thai == "live" and self.cong_khai)
        )

    def kiem_tra_mo(self, ds: list[int], da_duyet: set[int]):
        if self.trang_thai != "draft" or self.luu_tru:
            raise ValueError("Cần một vòng đang chuẩn bị")
        if not ds or len(ds) != len(set(ds)) or not set(ds) <= da_duyet:
            raise ValueError("Danh sách trùng, chưa được duyệt hoặc sai nội dung")

    def kiem_tra_ghi(self, phien_ban: int):
        if self.trang_thai != "live" or self.luu_tru:
            raise ValueError("Chỉ có thể ghi khi vòng đang diễn ra")
        if self.phien_ban != phien_ban:
            raise ValueError("Dữ liệu đã thay đổi. Tải lại bảng trước khi ghi")

    def kiem_tra_chot(self, ds_phieu: list[PhieuThi], so_luot: int, con_tra_soat: bool):
        if not ds_phieu or any(len(p.cac_luot) != so_luot for p in ds_phieu):
            raise ValueError("Phải ghi nhận đủ lượt, kể cả DNF/DNS")
        if con_tra_soat:
            raise ValueError("Còn yêu cầu chưa xử lý")


@dataclass(frozen=True)
class YeuCauTraSoat:
    ma_chu_phieu: int
    trang_thai_vong: str

    def kiem_tra_gui(self, ma_nguoi_gui: int):
        if self.ma_chu_phieu != ma_nguoi_gui:
            raise PermissionError("Chỉ được yêu cầu kiểm tra phiếu của mình")
        if self.trang_thai_vong != "live":
            raise ValueError("Vòng chưa mở hoặc đã khóa")
