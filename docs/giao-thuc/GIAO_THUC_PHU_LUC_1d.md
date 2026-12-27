# Phụ lục 1d (2026-12-22, trước khi chạy): hàng P2-eval24 và kiểm soát 24 ca eval

Hàng P2-eval24 đã được khai báo trong bảng của `docs/GIAO_THUC_PHU_LUC_1.md`. Phụ lục này ghi chi tiết cách chạy
trước khi có bất kỳ kết quả nào. Không sửa phụ lục 1, 1b, 1c hay các hàng đã đóng.

## Vai trò

- **Hậu kiểm**, không phải bằng chứng chính cho P2: các ca eval đã được xem trước khi thiết kế P2.
  Bằng chứng chính vẫn là P2-holdout ghép cặp với P1-holdout.
- So sánh mô tả với hàng M1-L1 (`runs/fresh-choice-eval_l1-20261212-01`) trên cùng 18 ca. Báo cáo phải ghi rõ
  "eval đã xem" bên cạnh mọi con số của hàng này.
- Kết quả nào cũng giữ nguyên, kể cả khi P2 không cải thiện trên eval.

## Hàng chạy

- **Mã:** `ops/run_fresh_choice_p2_eval.{py,sh}`. Pipeline là `ops/ext_v14.py` không sửa: cùng prompt v8/v9,
  `router_links`, `path_deviation_feedback_v2` cho A2, chính sách ECMP v2, model Qwen2.5-14B, temperature 0, seed 539,
  tối đa 5 lần sửa. Chỉ khác danh sách ca (split evaluation) và file kiểm soát.
- **Dữ liệu:** 18 ca eval static, OSPF, path (6 mỗi nhóm), trừ ca không qua kiểm soát. eBGP không thuộc hàng này.
- **Quy mô:** 3 lượt mỗi ca, tối đa 162 trajectory, trần 702 call. Chạy đúng một lần.
- **Đã kiểm offline (scratchpad, không gọi model, không deploy):** prepare, freeze, check đều đạt; 18 ca,
  162 trajectory; system prompt và options của payload đầu trùng với P2-holdout.

## Kiểm soát 24 ca eval (không gọi model)

- `scripts/eval_controls.py` (bản sao `scripts/extension_controls.py`, chỉ đổi split) chạy cấu hình tham chiếu và
  cấu hình nền của cả 24 ca, kể cả eBGP, với bộ chấm hiện hành. Output `runs/eval-controls-20261222-01/summary.json`.
- Tiêu chí v2 như phụ lục 1b (tham chiếu pass; nền không pass và có ít nhất một check fail rõ ràng), suy bằng
  `scripts/derive_extension_controls_v2.py` ra `results/eval-controls-v2-20261222.json`. Ca không đạt bị loại và được công bố.
- Kết quả kiểm soát eBGP được dùng lại cho hàng eBGP-eval nếu hàng đó được khai báo sau.

## Thứ tự chạy

`ops/queue_v5.sh`: kiểm soát eval → suy tiêu chí v2 → P2-eval24 setup → run. Runner dừng vì E thì hàng đợi tự
`resume`, tối đa 3 lần; E vẫn là E.

## Thống kê

Giống giao thức gốc: theo ca, bootstrap CI 95% 10.000 mẫu, seed 539, sign test. So B1/A1/A2 trong hàng; so
P2-eval24 với M1-L1 theo cặp ca chỉ mang tính mô tả.
