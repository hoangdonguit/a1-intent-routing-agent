# Phụ lục 1 của giao thức đánh giá: pipeline P2 và tập extension (khai báo 2026-12-22, trước mọi lần chạy model)

Giao thức gốc `docs/GIAO_THUC_DANH_GIA.md` và các hàng M1-L1 / M1-L0 không đổi và không chạy lại.
Phụ lục này khai báo các hàng mới **trước khi** chạy. Không hàng nào chọn phiên bản dựa trên 24 ca eval.

## Vì sao cần phụ lục này

Theo `docs/CHAN_DOAN_EVAL_L1.md`, có ba nguyên nhân làm kết quả eval thấp:
- 6 ca dev static/OSPF/path không có yêu cầu đường vòng, trong khi 15/18 ca eval có.
- Dev OSPF cho sẵn cost, còn eval OSPF bắt model tự chọn cost.
- Runner dừng A2 khi gặp ECMP, dù Batfish đã chứng minh cấu hình sai đường.

Mọi cải tiến dưới đây được rút ra **sau khi đã xem kết quả eval**. Vì vậy:
- 24 ca eval không còn là holdout sạch cho P2.
- Kết luận về P2 phải dựa trên **ext_holdout**: 12 ca trong `data/extension` (static, OSPF, path, mỗi nhóm 4 ca), chưa từng chạy model.
- Chia dev/holdout theo `scripts/split_extension.py`: seed 539, phân tầng theo việc có đường vòng hay không. File kết quả là `data/extension/split-v1.json`.

## Kiểm soát bộ chấm (không gọi model)

Script `scripts/extension_controls.py`, chạy qua `ops/run_extension_controls.sh`, ghi vào
`runs/extension-controls-20261222-01/summary.json`. Với mỗi ca:
- cấu hình tham chiếu phải **pass**;
- cấu hình nền phải **fail**.

Ca không đạt cả hai điều kiện bị loại khỏi mọi hàng. Danh sách ca bị loại được công bố.

## Pipeline P2 (v14, `ops/ext_v14.py`)

1. **Prompt:**
   - static và path dùng `prompts/frr-system-v8-path-knowledge.txt`: kiến thức đi vòng bắt buộc, mỗi đích một route, multipath vi phạm yêu cầu "mọi đường".
   - OSPF dùng `prompts/frr-system-v9-ospf-cost.txt`: OSPF chọn đường tổng cost nhỏ nhất; bằng cost thì thành ECMP; phải chỉnh cost để đường yêu cầu rẻ nhất một cách chặt.
   - Thêm `router_links` cho cả ba nhóm.
   - B1, A1 và A2 nhận cùng payload đầu.
2. **Phản hồi A2:** thêm `path_deviation_feedback_v2`, gồm router lệch đầu tiên, next hop cần dùng (lấy từ topology công khai), route hoặc cost hiện tại của ứng viên. Tối đa 8 mục lỗi. A1 vẫn chỉ nhận `FAIL`.
3. **Chính sách ECMP v2** (`ops/ext_common.ecmp_v2`) áp cho mọi phương pháp. Nếu E chỉ đến từ lab `*.ecmp: multipath detected` và Batfish báo path fail, thì kết luận là fail và trajectory được sửa tiếp. Mọi E khác giữ nguyên là E.
4. **Giữ nguyên:** model Qwen2.5-14B, options, temperature 0, seed 539, tối đa 5 lần sửa, guard và điều kiện dừng.

Mức gợi ý của P2 tương đương L2 cho static và OSPF, tức là kiến thức cơ chế, không phải đáp án theo ca. Phải công bố như vậy.

## Các hàng thí nghiệm

| Hàng | Ca | Lượt | Pipeline | Vai trò |
|---|---|---|---|---|
| P2-dev | ext_dev (12) | 1 | P2 | Phát triển. Được sửa P2 một lần nếu cần; mọi lần sửa ghi vào CHAN_DOAN |
| P1-holdout | ext_holdout (12) | 3 | L1 cũ + ECMP v2 | Đối chứng trên cùng holdout |
| P2-holdout | ext_holdout (12) | 3 | P2 (bản đóng băng sau P2-dev) | **Kết quả chính của cải tiến.** Chạy một lần |
| P2-eval24 | 18 ca eval (static/OSPF/path) | 3 | P2 | Hậu kiểm, ghi rõ "eval đã xem". Không dùng làm bằng chứng chính |

- **Thống kê:** giống giao thức gốc (bootstrap CI 95% theo ca, 10.000 mẫu, seed 539, sign test). So P2 với P1 theo cặp ca trên ext_holdout. Trong mỗi hàng, so B1/A1/A2 với nhau.
- **Độ nhạy cho M1-L1 / M1-L0 (offline):** chấm lại 10 lượt E do ECMP bằng chính sách v2 thì cả 10 thành fail. Số pass không đổi. Lỗi là các trajectory này đã bị dừng trước khi dùng hết ngân sách sửa.
