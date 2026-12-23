# Kết quả Vietnam Championship 2025

[Tệp CSV](vietnam_2025.csv) gồm 244 mã thí sinh, 15 nội dung tính thời gian, 27 vòng, 1.807 phiếu và 8.366 lượt. Mỗi dòng là một thí sinh trong một vòng của một nội dung. Tên và WCA ID được thay bằng mã nội bộ.

- `t1` đến `t5` dùng đơn vị 1/100 giây. Giá trị -1 là DNF, -2 là DNS, ô trống là lượt không có.
- `rank`, `best_cs` và `average_cs` dùng để kiểm tra kết quả sau khi xếp hạng. Với Best of 3, hệ thống xét lượt tốt nhất.
- Bản minh họa mô phỏng thứ tự nhập điểm của chung kết 3×3, dừng ở lượt 79 trong tổng số 80 lượt.

Để đối chiếu, lưu [JSON của WCA](https://www.worldcubeassociation.org/api/v0/competitions/VietnamChampionship2025/results) vào thư mục `runtime` với tên `wca.json`, rồi chạy `python -m tools.doi_chieu_wca runtime/wca.json`. Nhóm đối chiếu ngày 23/12/2026, sau khi loại Fewest Moves và Multi-Blind vì hai nội dung này có cách tính khác.

## Nguồn

- [WCA](https://www.worldcubeassociation.org/competitions/VietnamChampionship2025/results/by_person) công bố kết quả. [Điều 9](https://www.worldcubeassociation.org/regulations/#9f) quy định cách tính điểm.
- Nhóm tham khảo [WCA Live](https://github.com/thewca/wca-live), [WCIF](https://github.com/thewca/wcif) và cách viết hướng dẫn của [CampusFind](https://github.com/lpgiahuy/campus-find).
- [Lịch sử phát triển CubeRank trước bản phát hành](https://github.com/ntphat170706/CubeRank/commits/fb95c05998676633c5affbe44b0aca9a571eb5be).
