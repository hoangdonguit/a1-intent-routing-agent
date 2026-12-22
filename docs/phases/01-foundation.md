# Giai đoạn 01 — Foundation

Trạng thái: đã hoàn thành các chặng 01–04; xem [tiến độ](../progress.md) và
[bằng chứng môi trường](../environment.md). Tài liệu này mô tả phạm vi foundation;
không yêu cầu chạy lại công việc đã hoàn thành nếu người dùng chưa giao.

## Phạm vi triển khai

Đọc [AGENTS.md](../../AGENTS.md), [yêu cầu](../requirements.md), [kiến trúc](../architecture.md) và [môi trường](../environment.md).

Mục tiêu: project Python tối giản có CLI kiểm tra đầu vào, topology 3 router,
3 ca dev và oracle riêng, tests offline, preflight máy thật và ghi nhận tiến độ.
Đây chưa phải prototype agent/checkpoint; foundation không chạy model, Batfish
hay lab. Giới hạn không cài công cụ trong các prompt chỉ áp dụng foundation.
Các giai đoạn tiếp theo thực hiện theo phạm vi người dùng giao và quyền hiện hành.

## Kiểm tra và điều kiện hoàn thành

- Mọi lệnh kiểm tra phải có timeout kỹ thuật hợp lý. Nếu dependency thiếu,
  dùng Python standard library hoặc ghi blocker và tiếp tục phần độc lập.
- Không đánh đổi tính trung thực để hoàn thành checklist. Phần chưa làm được
  phải ghi pending và điều kiện tiếp tục, không trả pass giả.
- Hoàn thành khi có source/tests, lệnh chạy lại cụ thể, kết quả thật hoặc lỗi
  thật và docs/progress.md ghi rõ trạng thái, giới hạn và bước tiếp theo.
- Backlog ngoài foundation chỉ được triển khai khi thuộc phạm vi người dùng giao.
