# Vận hành các lượt chạy

Thư mục chứa runner, hàng đợi và tiện ích vận hành. Mọi runner dùng manifest có hash: nếu tệp nguồn
đã khóa bị đổi, hoặc thư mục output đã tồn tại, runner từ chối chạy. Không chạy lại runner của một
lượt đã đóng chỉ vì tệp còn trong thư mục.

## Runner fresh-choice (pipeline cuối)

| Runner | Lượt chạy |
|---|---|
| `run_fresh_choice_dev*.sh` | Các phiên bản dev (v1 đến v13), dùng để hiệu chỉnh trước khi khóa |
| `run_fresh_choice_eval_l0.sh`, `run_fresh_choice_eval_l1.sh` | 24 ca đánh giá với Qwen3-4B (L0) và Qwen2.5-14B (L1) |
| `run_fresh_choice_ext_p1h*.sh` | P1 trên 12 ca holdout mở rộng |
| `run_fresh_choice_ext_v14*.sh` | P2 trên ext-dev và holdout |
| `run_extension_controls.sh` | Kiểm soát tham chiếu và lỗi gieo cho bộ mở rộng (không gọi model) |
| `queue_*.sh` | Hàng đợi chạy tuần tự nhiều runner |

Mỗi runner nhận các lệnh con: `check` (không cần sudo), `setup`, `run`, `status`, `stop`, `recover`,
`resume`. Chạy lab cần sudo; mật khẩu nhập trong Terminal, runner không đọc hay lưu mật khẩu.

- `stop_after_round.sh <thư-mục-run>`: dừng sau khi chấm xong vòng hiện tại và khôi phục lab.
- Sau mất điện: `recover` rồi `resume`; lượt đang dở giữ trạng thái E và không được gọi lại ngầm.
- Không xóa lockfile hay state để vượt qua runner đang hoạt động.

## Runner lịch sử

Các runner `run_bgp_*`, `run_dev_hybrid.sh`, `finish_*`, `continue_*` và các tệp Python `run_*`
thuộc các đợt chẩn đoán BGP và hiệu chỉnh tháng 11–12/2026. Chúng được giữ vì manifest và hash của
kết quả đã lưu còn tham chiếu tới; không dùng cho lượt chạy mới. Hồ sơ chi tiết ở `docs/phases/` và
[nhật ký sự cố](../docs/troubleshooting/nhat-ky-su-co-2026-11-12.md).

Chỉ gắn nhãn pass khi đủ kiểm tra cú pháp, phạm vi giao thức, Batfish, lab và bằng chứng đường đi,
không có bất đồng. Bằng chứng thô và trọng số model nằm ngoài Git (`runs/`, `models/`).

Kiểm tra offline: `python3 -m unittest discover -s ops -p 'test_*.py'`.
