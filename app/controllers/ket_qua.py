"""REST API cho điểm số, giải trình và thông báo SSE sau commit."""

import asyncio
import time

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app import phan_hoi as r
from app import schemas as s
from app.access import DB, Admin, User, Viewer
from app.db import database
from app.services import ket_qua as service

router = APIRouter(prefix="/api", tags=["Kết quả"])
# FastAPI đã đưa HTTPBearer vào đặc tả. {} bổ sung lựa chọn xem với tư cách khách.
XEM_CONG_KHAI = {"security": [{}]}


def privileged(viewer):
    return viewer is not None and viewer["role"] == "organizer"


@router.get(
    "/rounds/{rid}/rankings",
    openapi_extra=XEM_CONG_KHAI,
    responses=r.phan_hoi_loi(401, 403, 404),
    summary="Xem bảng xếp hạng theo phiên bản",
)
def rankings(rid: int, db: DB, user: Viewer, version: int | None = None) -> r.BangXepHang:
    """Bảng hạng hiện tại hoặc sau N lần nhập, sửa điểm. Đơn vị 1/100 giây."""
    return service.board(db, rid, version, privileged(user))


@router.get(
    "/rounds/{rid}/cards/{cid}/explanation",
    openapi_extra=XEM_CONG_KHAI,
    responses=r.phan_hoi_loi(401, 403, 404),
    summary="Giải thích thành tích và thứ hạng",
)
def explanation(
    rid: int, cid: int, db: DB, user: Viewer, version: int | None = None
) -> r.GiaiThichPhieu:
    """Xem từng lượt sau phạt, cách chọn lượt, phép tính và tiêu chí phụ tại phiên bản đã chọn."""
    return service.explanation(db, rid, cid, version, privileged(user))


@router.get(
    "/rounds/{rid}/my-card", responses=r.phan_hoi_loi(401, 404), summary="Xem phiếu thi cá nhân"
)
def my_card(rid: int, db: DB, user: User) -> r.PhieuCaNhan:
    """Xem phiếu của chính mình để tra soát, kể cả khi bảng hạng chưa công bố."""
    return service.phieu_ca_nhan(db, rid, user["id"])


@router.get(
    "/rounds/{rid}/chase",
    openapi_extra=XEM_CONG_KHAI,
    responses=r.phan_hoi_loi(401, 403, 404, 422),
    summary="Tính mốc vượt đối thủ ở lượt cuối",
)
def chase(
    rid: int, card_id: int, rival_id: int, db: DB, user: Viewer, version: int | None = None
) -> r.MocVuot:
    """Mốc vượt một đối thủ đã hoàn thành Ao5, giữ nguyên các kết quả khác."""
    return service.chase(db, rid, card_id, rival_id, version, privileged(user))


@router.get(
    "/rounds/{rid}/compare",
    openapi_extra=XEM_CONG_KHAI,
    responses=r.phan_hoi_loi(401, 403, 404),
    summary="So sánh hai phiên bản",
)
def compare(rid: int, before: int, after: int, db: DB, user: Viewer) -> list[r.ThayDoiThuHang]:
    return service.compare(db, rid, before, after, privileged(user))


@router.get(
    "/rounds/{rid}/history",
    responses=r.phan_hoi_loi(401, 403, 404),
    summary="Xem lịch sử nhập và sửa điểm",
)
def history(rid: int, db: DB, admin: Admin) -> list[r.LichSuGhi]:
    return service.history(db, rid)


@router.post(
    "/rounds/{rid}/cards/{cid}/attempts",
    responses=r.phan_hoi_loi(401, 403, 404, 409),
    status_code=201,
    summary="Ghi lượt thi",
)
def submit(rid: int, cid: int, body: s.GhiLuotThi, db: DB, admin: Admin) -> r.LuotDaGhi:
    return service.record(db, rid, cid, body, admin["id"])


@router.put(
    "/rounds/{rid}/cards/{cid}/attempts/{number}",
    responses=r.phan_hoi_loi(401, 403, 404, 409),
    summary="Sửa lượt thi kèm lý do",
)
def correct(
    rid: int, cid: int, number: int, body: s.SuaLuotThi, db: DB, admin: Admin
) -> r.LuotDaGhi:
    """Nếu thời gian gốc, trạng thái và mức phạt giữ nguyên, trả 409 và giữ phiên bản."""
    return service.record(db, rid, cid, body, admin["id"], number)


@router.post(
    "/rounds/{rid}/finalize", responses=r.phan_hoi_loi(401, 403, 404, 409), summary="Chốt vòng thi"
)
def finish(rid: int, body: s.PhienBan, db: DB, admin: Admin) -> r.ChotVong:
    return service.finalize(db, rid, body.version)


@router.post(
    "/cards/{cid}/appeals",
    responses=r.phan_hoi_loi(401, 403, 409),
    status_code=201,
    summary="Gửi yêu cầu kiểm tra điểm",
)
def appeal(cid: int, body: s.NoiDungTraSoat, db: DB, user: User) -> r.DinhDanh:
    return service.appeal(db, cid, user["id"], body.message)


@router.get("/appeals", responses=r.phan_hoi_loi(401), summary="Xem yêu cầu kiểm tra theo quyền")
def appeals(db: DB, user: User) -> list[r.TraSoat]:
    return service.appeals(db, privileged(user), user["id"])


@router.put(
    "/appeals/{aid}", responses=r.phan_hoi_loi(401, 403, 409), summary="Phản hồi yêu cầu kiểm tra"
)
def resolve(aid: int, body: s.NoiDungTraSoat, db: DB, admin: Admin) -> r.TraLoi:
    return service.resolve(db, aid, admin["id"], body.message)


def public_state(path, rid):
    # Đọc qua kết nối khác, chỉ thấy thay đổi đã commit. Không giữ DB khi chờ.
    with database(path) as db:
        rnd = service.get_round(db, rid)
        service.check_view(rnd, False)
        return rnd["version"], rnd["state"]


@router.get(
    "/rounds/{rid}/stream",
    response_class=StreamingResponse,
    responses={
        **r.phan_hoi_loi(403, 404),
        200: {
            "content": {
                "text/event-stream": {
                    "schema": {"type": "string", "example": "id: 80\ndata: 80,live\n\n"}
                }
            }
        },
    },
    summary="Theo dõi cập nhật trực tiếp",
)
def stream(rid: int, request: Request):
    """Kênh công khai chỉ báo số phiên bản. Client lấy lại snapshot qua GET."""
    path = request.app.state.path
    public_state(path, rid)

    async def events():
        sent = None
        last = time.monotonic()
        while not await request.is_disconnected():
            pair = await asyncio.to_thread(public_state, path, rid)
            if pair != sent:
                version, state = pair
                yield f"id: {version}\ndata: {version},{state}\n\n"
                sent = pair
                last = time.monotonic()
                if state == "final":
                    return
            elif time.monotonic() - last > 12:
                yield ": keepalive\n\n"
                last = time.monotonic()
            await asyncio.sleep(0.6)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
