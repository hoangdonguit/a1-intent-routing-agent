# Phụ lục 1b (2026-12-21, trước mọi kết quả model trên ext_dev OSPF và ext_holdout)

## 1. Tiêu chí kiểm soát v2

Kiểm soát v1 (`runs/extension-controls-20261222-01/summary.json`):
- Cả 24 cấu hình tham chiếu đều pass.
- Cấu hình nền static và path đều fail.
- Cấu hình nền OSPF (8 ca) ra `environment_error`. Cấu hình nền không chạy OSPF, nên lab gặp bảng neighbor rỗng và báo "Unsupported FRR OSPF neighbor JSON shape". Batfish vẫn báo `fail` rõ ràng ở `ospf_interface:*`.

Mục đích của kiểm soát là bộ chấm không bao giờ cho cấu hình sai pass. Vì vậy tiêu chí v2 là:
- tham chiếu phải pass;
- cấu hình nền không được pass, và phải có ít nhất một check `fail` rõ ràng.

Tiêu chí v2 được suy ra chỉ từ dữ liệu kiểm soát, không đọc file nào khác (`scripts/derive_extension_controls_v2.py`, ghi ra
`results/extension-controls-v2-20261221.json`). Kết quả: dùng được 24/24 ca. Khi đổi tiêu chí, chưa có kết quả model nào trên các ca này.

## 2. Hàng thay đổi

| Hàng | Thay đổi |
|---|---|
| P2-dev (`runs/fresh-choice-ext_dev_v14-20261222-01`) | Chạy theo tiêu chí v1 nên chỉ có 8 ca static và path. Không dừng, không sửa |
| **P2-dev-OSPF** (mới, `ops/run_fresh_choice_ext_v14o.*`) | 4 ca OSPF của ext_dev, 1 lượt, pipeline P2 giữ nguyên. Hai hàng P2-dev và P2-dev-OSPF cộng lại thành P2-dev đủ 12 ca |
| **P1-holdout v2** (`ops/run_fresh_choice_ext_p1h2.*`) | Thay hàng `p1h` (chưa từng chạy), dùng đủ 12 ca holdout kể cả OSPF |
| P2-holdout | Như phụ lục 1, dùng tiêu chí v2 |

Hàng đợi chạy: `ops/queue_v2.sh`.
