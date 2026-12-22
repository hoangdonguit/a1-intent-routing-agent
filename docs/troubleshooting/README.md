# Xử lý sự cố

Nguyên tắc chung: giữ nguyên output cũ, kiểm tra manifest và hash trước khi thao tác, xác nhận không
có runner khác đang chạy. Không xóa lockfile hay state để ép chạy tiếp, không sửa grader để cứu pass.

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Runner từ chối chạy: `frozen source changed` hoặc output đã tồn tại | Một tệp đã khóa bị đổi, hoặc thư mục run đã có | Không sửa hash cũ. Tạo phiên bản mới (`-v2`) kèm manifest riêng, ghi lý do |
| Batfish `connection refused` | Container Batfish dừng (thường sau mất điện) | Khởi động lại theo [hướng dẫn Batfish](../reproducibility/batfish.md), kiểm health rồi mới `resume` |
| Lượt bị ghi E vì isolation fail | Container của project khác chạy cùng lúc, hoặc route host đổi (Wi-Fi) | Dừng container lạ, ổn định mạng host, rồi `resume`; lượt đã ghi E giữ nguyên |
| Lab báo `multipath detected` (ECMP) | Cấu hình tạo nhiều đường bằng nhau | Chính sách ECMP v2: nếu Batfish chứng minh sai đường thì tính `fail` để agent sửa tiếp; còn lại giữ E |
| JSON hợp lệ nhưng FRR báo lỗi cú pháp | Model sinh lệnh không tồn tại, sai context, tự làm neighbor với chính mình | Xem `syntax-result` từng router; cấu hình chưa qua kiểm cú pháp không được nạp lab |
| BGP Established nhưng không nhận prefix | FRR bật mặc định `ebgp-requires-policy`; thiếu route-map import/export | Lỗi của cấu hình sinh ra, không phải lỗi hạ tầng; kiểm RIB và prefix, không dựa vào ping |
| Batfish và lab bất đồng | Giới hạn mô hình Batfish hoặc khác biệt runtime | Giữ cả hai kết luận và ghi E; không chọn bên có lợi |
| Output model bị cắt hoặc vượt context | `num_predict` hoặc context quá nhỏ | Kiểm `done_reason`, số token; đổi tham số chỉ trong phiên bản dev mới |
| `sudo: a password is required` | Lệnh lab cần root | Chạy lệnh đã chuẩn bị trong Terminal riêng; không đưa mật khẩu vào log |
| Mất điện giữa lượt chạy | Lượt đang sinh bị gián đoạn | Mở máy, chạy `recover` rồi `resume` của runner tương ứng; lượt dở giữ E, không gọi lại ngầm |

Trước khi tắt máy giữa một hàng chạy, dùng `ops/stop_after_round.sh <thư-mục-run>`: runner chấm xong
vòng hiện tại, khôi phục lab rồi thoát; `resume` sau đó không mất lượt.

Nhật ký sự cố chi tiết tháng 11–12/2026 (các đợt BGP, inline policy, controller) giữ nguyên tại
[nhat-ky-su-co-2026-11-12.md](nhat-ky-su-co-2026-11-12.md).
