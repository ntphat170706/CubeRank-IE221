"""Controller HTTP cho tài khoản, giải đấu và đăng ký."""

from fastapi import APIRouter

from app import phan_hoi as r
from app import schemas as s
from app.access import DB, Admin, User
from app.seed import create_demo
from app.services import giai_dau as service

router = APIRouter(prefix="/api")


@router.post(
    "/auth/register", status_code=201, tags=["Tài khoản"], summary="Đăng ký tài khoản thí sinh"
)
def register(body: s.DangKyTaiKhoan, db: DB) -> r.TaiKhoan:
    return service.register(body, db)


@router.post("/auth/login", tags=["Tài khoản"], summary="Đăng nhập")
def login(body: s.DangNhap, db: DB) -> r.PhienDangNhap:
    return service.login(body, db)


@router.post("/auth/logout", tags=["Tài khoản"], summary="Đăng xuất")
def logout(db: DB, user: User) -> r.DangXuat:
    return service.logout(db, user)


@router.post(
    "/demo", tags=["Giải đấu"], status_code=201, summary="Tạo bản sao chung kết để thực hành"
)
def copy_final(db: DB, admin: Admin) -> r.BanMinhHoa:
    return create_demo(db)


@router.get("/catalog", tags=["Giải đấu"], summary="Xem danh mục giải và vòng thi")
def catalog(db: DB) -> r.DanhMuc:
    return service.catalog(db)


@router.post("/competitions", tags=["Giải đấu"], status_code=201, summary="Tạo giải đấu")
def new_competition(body: s.TaoGiaiDau, db: DB, admin: Admin) -> r.DinhDanh:
    return service.new_competition(body, db)


@router.post(
    "/competitions/{competition_id}/events",
    tags=["Giải đấu"],
    status_code=201,
    summary="Thêm nội dung thi",
)
def add_event(competition_id: int, body: s.ThemNoiDungThi, db: DB, admin: Admin) -> r.DinhDanh:
    return service.add_event(competition_id, body, db)


@router.post(
    "/events/{event_id}/rounds", status_code=201, tags=["Giải đấu"], summary="Tạo vòng thi"
)
def new_round(event_id: int, body: s.TaoVongThi, db: DB, admin: Admin) -> r.DinhDanh:
    return service.new_round(event_id, body, db)


@router.post(
    "/events/{event_id}/registrations",
    status_code=201,
    tags=["Đăng ký thi"],
    summary="Đăng ký dự thi",
)
def sign_up(event_id: int, db: DB, user: User) -> r.DinhDanh:
    return service.sign_up(event_id, db, user)


@router.get("/registrations", tags=["Đăng ký thi"], summary="Xem danh sách đăng ký theo quyền")
def registrations(db: DB, user: User, event_id: int | None = None) -> list[r.DonDangKy]:
    return service.registrations(db, user, event_id)


@router.put("/registrations/{rid}", tags=["Đăng ký thi"], summary="Duyệt hoặc hủy duyệt đăng ký")
def approve(rid: int, body: s.DuyetDangKy, db: DB, admin: Admin) -> r.KetQuaDuyet:
    return service.approve(rid, body, db)


@router.delete("/registrations/{rid}", tags=["Đăng ký thi"], summary="Rút đơn đăng ký dự thi")
def withdraw(rid: int, db: DB, user: User) -> r.RutDon:
    return service.withdraw(rid, db, user)


@router.post("/rounds/{rid}/start", tags=["Giải đấu"], summary="Mở vòng thi")
def start(rid: int, body: s.DanhSachDuThi, db: DB, admin: Admin) -> r.MoVong:
    return service.start(rid, body, db)
