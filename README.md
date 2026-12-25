# CubeRank Live

Đồ án IE221, nhóm 22. Ban tổ chức nhập điểm thi Rubik, thí sinh kiểm tra phiếu cá nhân và khán giả theo dõi bảng xếp hạng trực tiếp.

## Chạy trên Windows

Cài Python 3.13 và Git. Mở PowerShell và chạy

```powershell
git clone https://github.com/ntphat170706/CubeRank-IE221.git
cd CubeRank-IE221
.\run.ps1 -Demo
```

Mở [bảng xếp hạng](http://127.0.0.1:8222/) và [Swagger UI](http://127.0.0.1:8222/docs). Tài khoản mẫu được in trong PowerShell. Mỗi lần chạy thử, hệ thống tạo một bản sao riêng.

- Ban tổ chức nhập lượt cuối của K là **6,81 giây**, sau đó sửa thành **6,85 giây** và ghi lý do. Chọn **Phân tích** để so sánh hai phiên bản 80 và 81. Tua về phiên bản 79 để đổi đối thủ và xem mốc khi bị phạt +2.
- Thí sinh `thisinh22` đăng nhập qua Swagger, dùng `access_token` ở nút Authorize rồi gọi `GET /api/rounds/28/my-card` để xem phiếu K. Khi tạo lại demo, dùng `round_id` mới thay cho `28`. Mỗi vòng có phiếu riêng cho cùng một tài khoản K.

Để lưu kết quả qua nhiều lần chạy, dùng `.\run.ps1` và mở [cổng 8221](http://127.0.0.1:8221/). SQLite lưu dữ liệu trong `runtime/cuberank.db`. Thông tin đăng nhập ban đầu nằm trong `runtime/cuberank.admin.txt`.

Khi nâng cấp từ bản cũ, hãy dừng máy chủ và sao lưu thư mục `runtime` trước khi chạy lại. Lần khởi động đầu tiên tự chuyển bảng đăng ký sang cách cấp mã mới, giữ nguyên các đơn và phiếu hiện có. Hãy tải lại danh sách trước khi duyệt vì hệ thống không biết những mã đã xóa trước khi nâng cấp.

## API và kiểm thử

[Danh sách API](docs/api.md) · [OpenAPI](docs/openapi.json) · [Postman](docs/CubeRank.postman_collection.json) · [Dữ liệu và nguồn](data/README.md)

Trong bản demo, đặt `baseUrl` của Postman là `http://127.0.0.1:8222/api` và `adminPassword` là mật khẩu ban tổ chức. Chạy các yêu cầu theo thứ tự.

Khi duyệt đơn, gửi `approved` bằng giá trị JSON `true` hoặc `false`. Khi mở vòng, gửi `registration_ids` dưới dạng danh sách số nguyên dương. Luôn dùng mã trả về khi đăng ký, kể cả khi thí sinh rút đơn rồi nộp lại.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -X utf8 -m tools.kiem_tra_dong_thoi
```

Chạy `python -m pytest -q -s tests/test_lam_tron.py` trong môi trường ảo để xem ảnh hưởng của cách làm tròn trên 1.807 phiếu. Với `pytest-cov`, lệnh `python -m pytest --cov=app -q` cho độ phủ dòng lệnh 95% trên Python 3.13.
