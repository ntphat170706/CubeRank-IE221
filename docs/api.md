# Danh sách API

| Phương thức | URL | Chức năng | Hàm xử lý |
|---|---|---|---|
| POST | `/api/auth/register` | Đăng ký tài khoản thí sinh | `register` |
| POST | `/api/auth/login` | Đăng nhập | `login` |
| POST | `/api/auth/logout` | Đăng xuất | `logout` |
| POST | `/api/demo` | Tạo bản sao chung kết để thực hành | `copy_final` |
| GET | `/api/catalog` | Xem danh mục giải và vòng thi | `catalog` |
| POST | `/api/competitions` | Tạo giải đấu | `new_competition` |
| POST | `/api/competitions/{competition_id}/events` | Thêm nội dung thi | `add_event` |
| POST | `/api/events/{event_id}/rounds` | Tạo vòng thi | `new_round` |
| POST | `/api/events/{event_id}/registrations` | Đăng ký dự thi | `sign_up` |
| GET | `/api/registrations` | Xem danh sách đăng ký theo quyền | `registrations` |
| PUT | `/api/registrations/{rid}` | Duyệt hoặc hủy duyệt đăng ký | `approve` |
| DELETE | `/api/registrations/{rid}` | Rút đơn đăng ký dự thi | `withdraw` |
| POST | `/api/rounds/{rid}/start` | Mở vòng thi | `start` |
| GET | `/api/rounds/{rid}/rankings` | Xem bảng xếp hạng theo phiên bản | `rankings` |
| GET | `/api/rounds/{rid}/cards/{cid}/explanation` | Giải thích thành tích và thứ hạng | `explanation` |
| GET | `/api/rounds/{rid}/my-card` | Xem phiếu thi cá nhân | `my_card` |
| GET | `/api/rounds/{rid}/chase` | Tính mốc vượt đối thủ ở lượt cuối | `chase` |
| GET | `/api/rounds/{rid}/compare` | So sánh hai phiên bản | `compare` |
| GET | `/api/rounds/{rid}/history` | Xem lịch sử nhập và sửa điểm | `history` |
| POST | `/api/rounds/{rid}/cards/{cid}/attempts` | Ghi lượt thi | `submit` |
| PUT | `/api/rounds/{rid}/cards/{cid}/attempts/{number}` | Sửa lượt thi kèm lý do | `correct` |
| POST | `/api/rounds/{rid}/finalize` | Chốt vòng thi | `finish` |
| POST | `/api/cards/{cid}/appeals` | Gửi yêu cầu kiểm tra điểm | `appeal` |
| GET | `/api/appeals` | Xem yêu cầu kiểm tra theo quyền | `appeals` |
| PUT | `/api/appeals/{aid}` | Phản hồi yêu cầu kiểm tra | `resolve` |
| GET | `/api/rounds/{rid}/stream` | Theo dõi cập nhật trực tiếp | `stream` |
