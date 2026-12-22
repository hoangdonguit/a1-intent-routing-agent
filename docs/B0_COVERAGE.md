# Coverage B0 (SyNET gốc) trên 24 ca eval: Y19 (2026-12-21)

Nguồn duy nhất là kết quả primary đã đóng. Không chạy lại gì.
- Lượt chính thức: `results/official-structured-20261112/trials.csv` (cột `status`, `solver_seconds`).
- Nguyên nhân E: `results/official-structured-20261112/environment-errors.json`.
- Chấm lại path: `results/structured-saved-recovery-20261116/b0-b1-common-sensitivity.json`.
- Phạm vi adapter: `docs/reproducibility/synet.md` (commit SyNET `8d5c424e…`, seed 539, timeout 120 s).

B0 không dùng LLM nên không phụ thuộc model. Nó được dùng lại cho mọi so sánh, kể cả với các run
14B mới, nhưng chỉ trên phần chung mà adapter hỗ trợ. Unsupported **không** được đổi thành pass và
**không** bị loại khỏi mẫu số.

| Nhóm (6 ca × 3 lượt) | Primary chính thức | Nguyên nhân | Chấm lại path (sensitivity) |
|---|---|---|---|
| static 01–06 | 18 pass | Solver và renderer static đã kiểm chứng | 18 pass (endpoint gốc, không đổi) |
| path_regression 01–06 | 18 environment_error | `batfish_connection_refused` (Batfish không phản hồi trong run primary) | 18 pass (Batfish mới + bằng chứng lab đã lưu; **không** phải run độc lập mới) |
| OSPF 01–06 | 18 unsupported | Adapter chưa xác minh `-m ospf` và renderer OSPF | — |
| eBGP/prefix 01–06 | 18 unsupported | Chưa có adapter FRR multi-AS; BGP đơn giản bị timeout | — |
| **Tổng 24 ca** | **18 P / 18 E / 36 U** trên 72 lượt | | Phần chung 12 ca: 36/36 pass |

- **Thời gian:** solver trung bình 0,43 s mỗi lượt, tổng mỗi lượt khoảng 22,7 s (gần như toàn bộ là
  kiểm chứng). Token không áp dụng (không có LLM).
- **Phần chung với các nhánh Qwen:** 12 ca static và path. So sánh B0 với B1/A1/A2 chỉ hợp lệ trên 12
  ca này. OSPF và eBGP chỉ so được giữa các nhánh Qwen với nhau.
- **Kết quả primary:** trên phần chung, B1 (Qwen3-4B) kém B0 với hiệu −0,83, CI 95% [−1; −0,58],
  case tốt/bằng/kém = 0/2/10.

## Đặt cạnh Eval L1 (14B), chỉ phần chung, số lượt pass/18

So sánh này chỉ mang tính mô tả. B0 path lấy từ chấm lại (sensitivity), không phải run độc lập. Model,
prompt và thời điểm chạy đều khác nhau.

| Nhóm | B0 | B1 14B | A1 14B | A2 14B |
|---|---|---|---|---|
| static | 18 | 0 | 0 | 3 |
| path | 18 (sensitivity) | 6 | 5 | 6 |

**Diễn giải:**
- SyNET là bộ tổng hợp hình thức. Với yêu cầu đường đi tường minh, nó suy ra đúng next hop cho cả
  đường vòng.
- Các nhánh LLM hỏng chính ở đường vòng (`docs/CHAN_DOAN_EVAL_L1.md` §3).
- Đổi lại, B0 không phủ OSPF và eBGP: 36/72 lượt là unsupported.
