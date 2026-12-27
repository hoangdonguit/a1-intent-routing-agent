# Giao thức đánh giá (KHÓA PHẦN M1-L1 và M1-L0 ngày 2026-12-12; hash ở `docs/GIAO_THUC_DANH_GIA.lock.json`; các hàng khác chưa khóa)
Nguồn cam kết: `Group12_Proposal.pdf` (mục 5–6), đề `NT539.R11_DeTai_CuoiKy.pdf` (A1), `docs/YEUCAU_DOAN.md`.
## Nhánh
B0 SyNET (không LLM, kết quả primary giữ nguyên, model-độc-lập); B1 Qwen một lần; A1 agent nhận PASS/FAIL; A2 agent nhận lỗi có cấu trúc. Tối đa 5 lần sửa; 3 lượt/ca.
## Ma trận chạy (khai báo trước; chỉ chạy đúng các dòng này)
| Mã | Nội dung | Model | Input | Ca | Trạng thái |
|---|---|---|---|---|---|
| D9 | Dev đóng băng pipeline | 14B | structured | 8 dev | chuẩn bị xong (`runs/fresh-choice-dev-v9-20261211-01`) |
| M1 | **Kết quả chính** | 14B | structured | 24 eval | sau khi khóa theo D9 |
| M2 | Tiếng Việt end-to-end (báo cáo riêng, PD §5) | 14B | VN | 24 eval | cần dev VN trước (chưa có) |
| M3 | Thang model, cùng pipeline đã khóa | 7B, 4B | structured | 24 eval | sau M1 |
| M4 | Ablation pipeline: primary (v1, không router_links) vs đã cải tiến | 14B | structured | 24 eval | sau M1, nếu đủ giờ |
| M5 | Độ bền: đổi tên/IP; lặp temperature>0 nhiều seed (cùng thiết lập cho cả ba nhánh) | 14B | structured | tập con khai báo | sau M1 |
| M6 | Bộ ca mở rộng sinh tự động (oracle độc lập), báo cáo riêng | 14B | structured | N ca ext | cần generator |
## Quy tắc
- Chọn model/prompt/phương pháp chỉ theo dev. 24 ca eval chạy đúng một lần cho mỗi dòng M; không sửa sau khi thấy kết quả; kết quả âm được giữ.
- B1/A1/A2 cùng model, input, cài đặt sinh. Primary 4B (đóng) là lịch sử, không ghi đè; lệch so với proposal (4B→14B, context) ghi ở báo cáo.
- Trạng thái pass/fail/environment_error; E tách riêng, nêu mẫu số. Giữ cả ba lượt trong cụm lấy mẫu theo ca.
## Phân tích
Bootstrap CI 95% theo ca (10.000 mẫu, seed 539), cặp A1–B1, A2–B1, A2–A1; số ca tốt hơn/ngang/kém; thêm kiểm định dấu theo ca; tỉ lệ sửa thành công **trong số ca B1 fail** (mẫu số riêng); tỉ lệ phá hồi quy; coverage B0 trên 24 ca.
## Khóa
Khóa 2026-12-12 chỉ cho hai hàng: M1-L1 (`runs/fresh-choice-eval_l1-20261212-01`) và M1-L0 (`runs/fresh-choice-eval_l0-20261212-01`), mỗi hàng chạy đúng một lần, 14B, structured, static/OSPF/path. Không có eBGP eval (không phủ; sẽ báo rõ). M2, M3, M4, M5, M6 và eBGP eval chỉ được chạy sau khi thêm phụ lục khai báo hàng và hash trước khi chạy. Không chọn, chỉnh prompt/feedback/model theo kết quả các hàng này. Kết quả âm giữ nguyên.

## Cập nhật 2026-12-11 (chưa khóa)
- M6 = `data/extension/` (32 ca, `scripts/build_extension_benchmark.py`, seed 539, trên 2 topology hiện có): đa luồng/transit, OSPF cost chọn bằng Dijkstra độc lập, không trùng 32 ca gốc. Reference UNVERIFIED: phải qua reference/fault controls bằng tool thật (cần sudo) trước khi dùng. Topology mới chưa làm (cần lab Containerlab mới).
- M3 = thang model trên pipeline L2: 4B Qwen3 (`v13b`), 7B Qwen2.5 (`v13a`), 14B Qwen2.5 (v9/v10). Khác họ model giữa 4B và 7B/14B: phải nêu như hạn chế.
- Thang gợi ý L0/L1/L2 là biến thí nghiệm, báo cáo cả ba mức; không chọn mức theo 24 ca eval.

## Hàng ma trận đã chuẩn bị chạy được (2026-12-12; CHƯA KHÓA, chưa chạy eval)
- M1-L1: `runs/fresh-choice-eval_l1-20261212-01` — 18 ca evaluation (static/OSPF/path), 14B, B1/A1/A2 × 3 lượt = 162 trajectory, trần 702 call. Pipeline L1 (như v9).
- M1-L0: `runs/fresh-choice-eval_l0-20261212-01` — 6 ca path, L0 (frr-system-v1, không router_links), 54 trajectory, trần 234 call. static/OSPF L0 = L1 (cùng prompt), không chạy lại.
- eBGP evaluation (6 ca) CHƯA có runner (grader/loader gắn dev). Phải báo "không phủ" cho tới khi có; không bỏ lặng lẽ. B0 SyNET dùng lại kết quả primary (độc lập model).
- Cơ sở calibration: `runs/evaluation-controls-official-01` (24 reference pass, 48 fault bị phát hiện); `freeze-eval` ghi hash. Không chạy lại calibration.
- Mỗi hàng chạy đúng 1 lần; kết quả không dùng để chọn/chỉnh gì.
