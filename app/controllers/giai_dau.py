"""Controller HTTP cho tài khoản, giải đấu và đăng ký."""

from fastapi import APIRouter, Request

from app import phan_hoi as r
from app import schemas as s
from app.access import DB, Admin, User
from app.seed import create_demo
from app.services import giai_dau as service

router = APIRouter(prefix="/api")


@router.post(
    "/auth/register",
    responses=r.phan_hoi_loi(409, 422),
    status_code=201,
    tags=["Tài khoản"],
    summary="Đăng ký tài khoản thí sinh",
)
def register(body: s.DangKyTaiKhoan, request: Request) -> r.TaiKhoan:
    return service.register(body, request.app.state.path)


@router.post(
    "/auth/login", responses=r.phan_hoi_loi(401, 422), tags=["Tài khoản"], summary="Đăng nhập"
)
def login(body: s.DangNhap, request: Request) -> r.PhienDangNhap:
    return service.login(body, request.app.state.path)


@router.post("/auth/logout", responses=r.phan_hoi_loi(401), tags=["Tài khoản"], summary="Đăng xuất")
def logout(db: DB, user: User) -> r.DangXuat:
    return service.logout(db, user)


@router.post(
    "/demo",
    responses=r.phan_hoi_loi(401, 403),
    tags=["Giải đấu"],
    status_code=201,
    summary="Tạo bản sao chung kết để thực hành",
)
def copy_final(request: Request, db: DB, admin: Admin) -> r.BanMinhHoa:
    return create_demo(db, ma_k_mau=request.app.state.ma_k_mau)


@router.get("/catalog", tags=["Giải đấu"], summary="Xem danh mục giải và vòng thi")
def catalog(db: DB) -> r.DanhMuc:
    return service.catalog(db)


@router.post(
    "/competitions",
    responses=r.phan_hoi_loi(401, 403, 422),
    tags=["Giải đấu"],
    status_code=201,
    summary="Tạo giải đấu",
)
def new_competition(body: s.TaoGiaiDau, db: DB, admin: Admin) -> r.DinhDanh:
    return service.new_competition(body, db)


@router.post(
    "/competitions/{competition_id}/events",
    responses=r.phan_hoi_loi(401, 403, 404, 409, 422),
    tags=["Giải đấu"],
    status_code=201,
    summary="Thêm nội dung thi",
)
def add_event(competition_id: int, body: s.ThemNoiDungThi, db: DB, admin: Admin) -> r.DinhDanh:
    return service.add_event(competition_id, body, db)


@router.post(
    "/events/{event_id}/rounds",
    responses=r.phan_hoi_loi(401, 403, 404, 409, 422),
    status_code=201,
    tags=["Giải đấu"],
    summary="Tạo vòng thi",
)
def new_round(event_id: int, body: s.TaoVongThi, db: DB, admin: Admin) -> r.DinhDanh:
    return service.new_round(event_id, body, db)


@router.post(
    "/events/{event_id}/registrations",
    responses=r.phan_hoi_loi(401, 403, 404, 409),
    status_code=201,
    tags=["Đăng ký thi"],
    summary="Đăng ký dự thi",
)
def sign_up(event_id: int, db: DB, user: User) -> r.DinhDanh:
    return service.sign_up(event_id, db, user)


@router.get(
    "/registrations",
    responses=r.phan_hoi_loi(401),
    tags=["Đăng ký thi"],
    summary="Xem danh sách đăng ký theo quyền",
)
def registrations(db: DB, user: User, event_id: int | None = None) -> list[r.DonDangKy]:
    return service.registrations(db, user, event_id)


@router.put(
    "/registrations/{rid}",
    responses=r.phan_hoi_loi(401, 403, 404, 409),
    tags=["Đăng ký thi"],
    summary="Duyệt hoặc hủy duyệt đăng ký",
)
def approve(rid: int, body: s.DuyetDangKy, db: DB, admin: Admin) -> r.KetQuaDuyet:
    return service.approve(rid, body, db)


@router.delete(
    "/registrations/{rid}",
    responses=r.phan_hoi_loi(401, 403, 404, 409),
    tags=["Đăng ký thi"],
    summary="Rút đơn đăng ký dự thi",
)
def withdraw(rid: int, db: DB, user: User) -> r.RutDon:
    return service.withdraw(rid, db, user)


@router.post(
    "/rounds/{rid}/start",
    responses=r.phan_hoi_loi(401, 403, 404, 409),
    tags=["Giải đấu"],
    summary="Mở vòng thi",
)
def start(rid: int, body: s.DanhSachDuThi, db: DB, admin: Admin) -> r.MoVong:
    return service.start(rid, body, db)
