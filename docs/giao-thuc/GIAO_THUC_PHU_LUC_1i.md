# Phụ lục giao thức 1i — cắt giảm hàng P1-six thành P1-six-A2

Khai báo 2026-12-26, trước mọi lần gọi model của hàng P1-six. Khóa hash: `docs/GIAO_THUC_PHU_LUC_1i.lock.json`.
Phụ lục 1h giữ nguyên (lock 1h vẫn được kiểm trong `ops/queue_v11.sh`).

## Thay đổi

- Hàng P1-six của phụ lục 1h (B1/A1/A2 × 3 lượt, 108 trajectory) **không chạy**. Thay bằng hàng **P1-six-A2**:
  `ops/run_fresh_choice_ext2_six_p1a2.{py,sh}` → `runs/fresh-choice-ext2_six_p1a2-20261226-01`. Giống hệt P1-six
  (pipeline P1 = eval L1 + ECMP v2, `ops/run_fresh_choice_ext_p1h.py` nhập không đổi; 12 ca sixrouter static/path;
  cùng kiểm soát `runs/extension2-controls-20261225-01`; 3 lượt), chỉ khác: **chỉ A2** (36 trajectory, tối đa 216 lần gọi).
- `ops/queue_v11.sh` thay phần cuối queue v10: chạy nốt P2-six (chỉ resume), rồi P1-six-A2. Dừng an toàn: `ops/stop_soon_v2.sh`.

## Lý do và thời điểm (công bố)

- Lý do duy nhất: thiếu thời gian. Đo trên máy này: B1 6,1 / A1 14,6 / A2 30,5 phút mỗi trajectory trên sixrouter
  (model 14B q4 trên GPU 4 GB, ~88% thời gian là sinh). P1-six đủ ≈ 30 h; chỉ A2 ≈ 18 h.
- Quyết định do người dùng đưa ra khi chưa có dữ liệu P1-six nào. Lúc đó P2-six đã chạy 75/108: B1 0/25, A1 0/25,
  A2 6 pass/16 fail/3 E. Người quyết định đã thấy các số này; ghi lại để người đọc tự đánh giá.

## Hệ quả cho phân tích (cố định trước)

- So sánh khai báo trên six: **A2 của P2-six vs A2 của P1-six-A2**, ghép cặp theo ca, bootstrap như phụ lục 1h.
- Đây là hiệu ứng **gộp** của P2 (prompt thêm cơ chế OSPF + `router_links` cho mọi phương pháp, và phản hồi v2 cho
  A2). Đã kiểm: ở holdout, message B1/A1 khác nhau giữa P1 và P2 (36/36 mỗi phương pháp, `transport-request.json`),
  nên không có B1/A1 của P1 trên six thì **không tách** được phần do prompt với phần do phản hồi.
- Bằng chứng gián tiếp (ghi rõ là suy luận, không phải phép đo trên six): ở holdout triangle3, số lượt pass B1/A1 không
  đổi P1→P2 (`results/ext-holdout-p2-vs-p1-20261222.json`); B1/A1 của P2-six báo đúng như đo, không suy ra P1.
- So sánh B1/A1/A2 trong P2-six (ba phương pháp, phụ lục 1h) không bị ảnh hưởng.

## Kiểm tra offline (2026-12-26)

Dry-run trong scratch với kiểm soát thật: manifest `methods=['A2']`, `trajectories=36`, `max_calls=216`,
`planned=36`; payload ban đầu (`prep/initial-treatment`, `run/initial`) trùng byte với dry-run của entry P1-six gốc
(12/12 ca), và khác P2-six như thiết kế. (Dòng in "Prepared 108 trajectories" của runner gốc là chuỗi cố định 9×số ca,
không phản ánh số trajectory.)
