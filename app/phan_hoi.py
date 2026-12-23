"""Cấu trúc JSON công khai. Thời gian được tính bằng đơn vị 1/100 giây."""

from typing import Literal

from pydantic import BaseModel, Field

NguonGiai = Literal["archive", "local", "demo"]
MaTheThuc = Literal["ao5", "mo3", "bo3"]
TrangThaiPhieu = Literal["pending", "complete", "absent", "dnf", "cutoff"]


class LoiAPI(BaseModel):
    detail: str


class LoiDuLieu(BaseModel):
    detail: str | list[dict]


def phan_hoi_loi(*cac_ma: int) -> dict:
    """Mỗi API chỉ công bố các lỗi có thể xảy ra trong luồng xử lý của nó."""
    mo_ta = {
        401: "Cần đăng nhập, sai thông tin đăng nhập hoặc phiên đã hết hạn.",
        403: "Không có quyền thực hiện hoặc vòng thi chưa công bố.",
        404: "Không tìm thấy dữ liệu theo mã hoặc phiên bản đã chọn.",
        409: "Dữ liệu trùng, phiên bản cũ hoặc trạng thái không cho phép thao tác.",
        422: "Dữ liệu không hợp lệ hoặc không thỏa điều kiện tính điểm.",
    }
    return {
        ma: {"model": LoiDuLieu if ma == 422 else LoiAPI, "description": mo_ta[ma]} for ma in cac_ma
    }


class DinhDanh(BaseModel):
    id: int


class TaiKhoan(DinhDanh):
    name: str
    role: Literal["competitor", "organizer"]


class PhienDangNhap(TaiKhoan):
    access_token: str
    token_type: Literal["bearer"]


class DangXuat(BaseModel):
    ok: bool


class BanMinhHoa(BaseModel):
    round_id: int
    card_id: int
    rival_id: int
    version: int


class GiaiDau(DinhDanh):
    name: str
    source: NguonGiai


class NoiDungThi(DinhDanh):
    code: str
    competition_id: int


class ThongTinVong(DinhDanh):
    code: str
    competition_id: int
    event_id: int
    name: str
    state: Literal["draft", "live", "final"]
    visibility: Literal["public", "after"]
    version: int
    competition: str
    source: NguonGiai


class DanhMuc(BaseModel):
    formats: dict[str, tuple[str, MaTheThuc]]
    competitions: list[GiaiDau]
    events: list[NoiDungThi]
    rounds: list[ThongTinVong]


class DonDangKy(DinhDanh):
    event_id: int
    user_id: int
    name: str
    approved: Literal[0, 1]


class KetQuaDuyet(DinhDanh):
    approved: bool


class RutDon(BaseModel):
    withdrawn: int


class MoVong(BaseModel):
    round_id: int
    state: Literal["live"]
    count: int


class PhieuCaNhan(DinhDanh):
    name: str
    times: list[int] = Field(description="Kết quả từng lượt sau phạt. -1 là DNF, -2 là DNS.")
    penalties: list[int]


class DongXepHang(PhieuCaNhan):
    rank: int | None
    status: TrangThaiPhieu
    best_cs: int | None
    score_cs: int | None


class BangXepHang(BaseModel):
    round: ThongTinVong
    title: str
    format: MaTheThuc
    size: int
    version: int = Field(description="Phiên bản dùng để tính bảng hạng.")
    current: bool
    rows: list[DongXepHang]


class ChiTietLuot(BaseModel):
    number: int
    value_cs: int
    penalty_cs: int
    counted: bool
    reason: str


class GiaiThichPhieu(DinhDanh):
    name: str
    version: int
    rank: int | None
    status: TrangThaiPhieu
    format: MaTheThuc
    best_cs: int | None
    score_cs: int | None
    attempts: list[ChiTietLuot]
    calculation: str
    ranking_reason: str


class MocVuot(BaseModel):
    version: int
    limit_cs: int | None = Field(
        description="Thời gian lớn nhất vẫn vượt đối thủ. null nếu không có giá trị thỏa.",
        examples=[681],
    )
    best_possible_cs: int | None
    worst_possible_cs: int | None
    wins_even_dnf: bool
    rival_score_cs: int
    rival_best_cs: int


class ThayDoiThuHang(BaseModel):
    before: DongXepHang
    after: DongXepHang


class LuotDaGhi(BaseModel):
    version: int
    card_id: int
    attempt_no: int


class LichSuGhi(LuotDaGhi):
    round_id: int
    raw_cs: int
    penalty_cs: int
    actor: int | None
    reason: str
    recorded_at: str


class ChotVong(BaseModel):
    state: Literal["final"]
    version: int


class TraSoat(DinhDanh):
    card_id: int
    round_id: int
    message: str
    response: str | None
    reviewer: int | None
    created_at: str


class TraLoi(DinhDanh):
    response: str
