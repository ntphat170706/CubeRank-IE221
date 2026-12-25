"""Kiểm tra dữ liệu JSON trước khi chuyển sang các lớp nghiệp vụ."""

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Ten = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
GhiChu = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class DuLieuDauVao(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DangNhap(DuLieuDauVao):
    username: str = Field(pattern="^[A-Za-z0-9_.-]{3,40}$")
    password: str = Field(min_length=8, max_length=128)


class DangKyTaiKhoan(DangNhap):
    name: Ten = Field(examples=["Nguyễn Minh Anh"])


class TaoGiaiDau(DuLieuDauVao):
    name: Ten = Field(examples=["Giải Rubik sinh viên UIT"])


class ThemNoiDungThi(DuLieuDauVao):
    code: str = Field(min_length=2, max_length=12, examples=["333"])


class TaoVongThi(DuLieuDauVao):
    name: Ten = Field(examples=["Chung kết"])
    visibility: Literal["public", "after"] = "public"


class DuyetDangKy(DuLieuDauVao):
    approved: bool = Field(strict=True)


class DanhSachDuThi(DuLieuDauVao):
    registration_ids: list[Annotated[int, Field(strict=True, gt=0)]] = Field(
        min_length=1, max_length=500
    )


class PhienBan(DuLieuDauVao):
    version: int = Field(ge=0, strict=True)


class GhiLuotThi(PhienBan):
    status: Literal["OK", "DNF", "DNS"] = "OK"
    raw_cs: int | None = Field(None, gt=0, lt=60000, strict=True)
    penalty_cs: Literal[0, 200] = 0

    @field_validator("penalty_cs", mode="before")
    @classmethod
    def kiem_tra_kieu_phat(cls, value):
        # Literal[0, 200] cũng nhận False do False == 0 trong Python.
        if type(value) is not int:
            raise ValueError("Mức phạt phải là số nguyên 0 hoặc 200")
        return value

    @model_validator(mode="after")
    def kiem_tra_luot_thi(self):
        if self.status == "OK":
            if self.raw_cs is None or self.raw_cs + self.penalty_cs >= 60000:
                raise ValueError("Lượt OK cần thời gian sau phạt dưới 10 phút")
        elif self.raw_cs is not None or self.penalty_cs:
            raise ValueError("DNF/DNS không nhập thời gian hoặc phạt")
        return self


class SuaLuotThi(GhiLuotThi):
    reason: GhiChu = Field(examples=["Đối chiếu phiếu gốc"])


class NoiDungTraSoat(DuLieuDauVao):
    message: GhiChu = Field(examples=["Kiểm tra lại lượt thi thứ ba"])
