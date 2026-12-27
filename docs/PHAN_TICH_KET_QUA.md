# Phân tích kết quả

Tổng hợp mọi phân tích trên các hàng chạy đã đóng. Bảng số chốt: [results/README.md](../results/README.md).
Đơn vị thống kê là ca; CI là bootstrap 95% theo ca (10.000 mẫu, seed 539); p là sign test hai phía, chưa hiệu chỉnh cho nhiều
so sánh. E không bao giờ là pass. "Gộp" trộn các nhóm tác vụ nên chỉ là số bổ sung. Mỗi nhóm 4–6 ca nên sign test theo nhóm
gần như không thể đạt p < 0,05. Các đường dẫn `runs/` là bằng chứng thô, không có trên GitHub.

## Phần A. P1 trên 24 ca eval (Qwen2.5-14B): vì sao thấp

Chẩn đoán sau khi chạy, không dùng để chỉnh lại hàng P1.

### A1. Metric bắt buộc của đề A1

Nguồn: `results/fresh-choice-eval-l1-metrics-20261221.json` (script `scripts/metrics_fresh_choice.py`,
test `tests/test_metrics_fresh_choice.py`). "Mỗi intent" = mỗi trajectory (một ca × một lượt).

| Phương pháp | Intent thỏa mãn | Cú pháp hợp lệ, lần sinh đầu | Cú pháp hợp lệ, mọi lần sinh khác `cycle` | Số vòng sửa TB (max) | Pass nhờ sửa | Token vào/ra TB | LLM / tool / tổng (giây TB) |
|---|---|---|---|---|---|---|---|
| B1 | 9/54 (E 1) | 52/53 | 52/53 | 0 | 0 | 1600 / 491 | 145 / 42 / 187 |
| A1 | 8/54 (E 1) | 53/53 | 53/65 | 1,00 (3) | 0 | 3649 / 1008 | 290 / 43 / 333 |
| A2 | 12/54 (E 12) | 53/53 | 92/92 | 1,28 (3) | 3 | 4837 / 1148 | 351 / 60 / 412 |

- Cú pháp gần như không còn là vấn đề: lần sinh đầu hợp lệ 158/159. Lỗi của A1 khi sửa là
  `codec_rejected` (10) và `syntax` (3): chỉ nhận "FAIL" nên đổi bừa và làm hỏng đầu ra.
- Không trajectory nào dùng hết 5 vòng sửa; tối đa 3. Lý do là guard dừng khi model trả lại cấu
  hình giống hệt (mục 2).
- Token là số đo thật từ Ollama; 3 vòng không có phản hồi (2 lệnh stop, 1 máy sập) không có token,
  không tính là 0. Thời gian LLM đo trên RTX 2050 4 GiB.
- Theo nhóm và thống kê ghép cặp: `results/fresh-choice-eval-l1-analysis-20261220.json` (mọi CI
  95% chứa 0, sign test p = 1).

### A2. Vì sao A1/A2 dừng ở `cycle`

`cycle` = cấu hình mới **trùng từng byte** với một cấu hình trước đó trong cùng trajectory
(so `candidate_sha256` trong `state.json`).

| Chuỗi vòng | Số trajectory |
|---|---|
| A1: fail → cycle (vòng 1 = vòng 0) | 39 |
| A1: fail → syntax → cycle | 3 |
| A1: fail → codec_rejected ×3 → guard dừng | 3 |
| A2: fail → cycle (vòng 1 = vòng 0) | 14 |
| A2: fail → fail → cycle (vòng 2 = vòng 1: 9; vòng 2 = vòng 0: 7) | 16 |
| A2: fail → pass (static_01) | 3 |

Nguyên nhân, kèm bằng chứng:
1. **A1 không có thông tin để sửa.** Tin nhắn phản hồi chỉ có 4 ký tự `FAIL`
   (`trials/evaluation_static_03--A1--0/round-1/payload.json`). Ở temperature 0, model trả lại
   đúng cấu hình cũ trong 39/46 trajectory A1 không pass.
2. **A2 có thông tin đúng nhưng không biết cách sửa.** Ví dụ `evaluation_ospf_03--A2--0` vòng 1:
   phản hồi nêu rõ đường mong muốn `H3→R3→R1→R2→H2` và đường quan sát được `H3→R3→R2→H2`, kèm route
   Batfish. Model vẫn trả lại cấu hình giống hệt vòng 0.
3. **Không cấu hình nào dùng `ip ospf cost`.** Đã kiểm `round-0/configs/*.conf` của cả 54 trajectory
   OSPF. Muốn ép đường vòng qua R1 trên tam giác chi phí bằng nhau thì phải tăng cost của liên kết
   trực tiếp. Model không dùng công cụ này, kể cả khi được báo sai đường.

### A3. Phát hiện chính: dev và eval lệch phân phối

Tôi đếm số router trên đường đi bắt buộc của từng ca (`public.json`, trường `required_path`).
Trên triangle3, đường 2 router là đường trực tiếp, còn đường 3 router là đường vòng.

| Tập | Ca có yêu cầu đường vòng (3 router) |
|---|---|
| Dev (6 ca static/OSPF/path; 2 ca eBGP không xét) | **0/6**: mọi đường đều trực tiếp |
| Eval (18 ca) | **15/18**: trừ static_01, ospf_01, path_01 |

Kết quả pass trên eval (mọi phương pháp):
- Ca chỉ cần đường trực tiếp: static_01 (chỉ A2, sau khi sửa), ospf_01 (cả ba), path_01 (cả ba).
- Ca cần đường vòng: chỉ **path_05** pass (B1 3/3, A1 2/3 + 1 E do stop, A2 3/3). Ca path dùng
  prompt có bảng liên kết (`frr-system-v7-adjacency`) và cho phép route tĩnh.
- Lỗi điển hình của B1: gói vẫn tới đích nhưng đi đường trực tiếp. Ví dụ static_02 quan sát
  `H1→R1→R2→H2` trong khi yêu cầu `H1→R1→R3→R2→H2`.

Hệ quả:
- Dev đạt 100% vì 6 ca dev static/OSPF/path **không kiểm năng lực đường vòng**. Đó là lỗi thiết kế
  phân chia dev/eval trong benchmark, không chỉ là prompt overfit.
- Prompt được chỉnh trên dev nên chưa từng gặp loại yêu cầu này. Cần công bố trong báo cáo.
- Mẫu hình này có từ trước: ở primary (Qwen3-4B), B1 chỉ pass static_01 và path_01 trong 12 ca
  phần chung (`results/structured-saved-recovery-20261116/b0-b1-common-sensitivity.json`).
- Vì vậy kết quả thấp chủ yếu đo việc **model không suy luận được đường vòng** (static: route
  next-hop qua router thứ ba; OSPF: cost). Vòng phản hồi không bù được thiếu hụt đó.

### A4. Environment error (14/162)

| Nguyên nhân | Số | Phương pháp |
|---|---|---|
| Lab gặp ECMP (`multipath detected`): grader không chứng minh được mọi nhánh | 10 | A2 |
| Container lạ trên máy (isolation fail) | 1 | A2 |
| Lệnh stop giữa lúc sinh (`operation_blocked`) | 2 | B1, A1 |
| Máy sập (`interrupted_attempt_retained`) | 1 | A2 |

- Ở các lượt ECMP đã xem (static_02), Batfish báo đường sai, nên đó nhiều khả năng là fail thật.
- Phân tích hiện tại tính E là không pass (cận dưới).
- Chấm lại offline bằng grader v2 phải khai báo trong phụ lục trước, và chưa làm.

### A5. Hướng tiếp theo (mỗi hướng là một hàng mới, khai báo trước, thử trên dev trước)

1. **Bổ sung ca dev có đường vòng.** Đây là sửa bộ dev, phải công bố là thay đổi sau khi thấy eval.
2. **Phản hồi kèm phản ví dụ và gợi ý cơ chế** (cost, next-hop) cho A2.
3. **Nhiều ứng viên** (temperature > 0) để tránh lặp câu trả lời cũ.

Các hướng này không thay thế hay chạy lại hàng M1-L1.

### A6. Eval L0 (path, không có bảng liên kết router) — 2026-12-22

Run `runs/fresh-choice-eval_l0-20261212-01`: 54/54 trajectory, 108 call, 0 E, restore pass.
Phân tích: `results/fresh-choice-eval-l0-analysis-20261222.json`; metric:
`results/fresh-choice-eval-l0-metrics-20261222.json`.

| path (6 ca × 3) | B1 | A1 | A2 |
|---|---|---|---|
| L0: pass | 3/18 (path_01) | 3/18 (path_01) | **6/18** (path_01, path_05 sửa ở vòng 5) |
| L1: pass (nhắc lại) | 6/18 (01, 05) | 5/18 (01, 05; 1 E do stop) | 6/18 (01, 05) |
| L0: A2 − B1 | +0,17, CI 95% [0; 0,5], tốt/bằng/kém 1/5/0, p = 1 | | |
| L0: vòng sửa TB (max) | 0 | 0,83 (1) | 2,17 (5) |
| L0: token vào/ra TB; tổng giây TB | 1370/467; 148 | 2917/855; 256 | 5834/1621; 507 |

- **Ca sửa thành công duy nhất dùng hết ngân sách:** `evaluation_path_regression_05--A2--*` (cả 3 lượt như nhau).
  - Vòng 0–2 và 4 sai đường: H1 → R1 → R2 → H2.
  - Vòng 3 bị chặn `protocol_scope` vì model thêm BGP vào ca chỉ cho phép static.
  - Vòng 5 đổi đúng route của R1 tới 192.168.2.0/24 sang next hop 10.0.13.2 (đi qua R3), và pass.
  - Đây là bằng chứng thật duy nhất cho thấy phản hồi có cấu trúc giúp sửa được một lỗi đường vòng trên eval.
- **Bảng liên kết (L1) giúp B1 tự giải path_05 ngay từ vòng 0.** Không có bảng (L0), B1 và A1 hỏng; chỉ A2 tới được đáp án sau 5 lần sửa.
- **Cả hai so sánh chỉ dựa trên 1 ca**, nên không có ý nghĩa thống kê (p = 1).

## Phần B. P2, ablation, eBGP, OSPF, mạng 6 router

### B1. P2-eval24 (18 ca, hậu kiểm: eval đã xem) — `results/eval-p2-vs-l1-20261226.json`

| Lượt pass/18 | L1 B1 | L1 A1 | L1 A2 | P2 B1 | P2 A1 | P2 A2 |
|---|---|---|---|---|---|---|
| static | 0 | 0 | 3 (7E) | 9 | 9 | 18 |
| OSPF | 3 (1E) | 3 | 3 (1E) | 3 (1E) | 3 (1E) | 9 (2E) |
| path | 6 | 5 (1E) | 6 (4E) | 12 | 15 | 18 |
| tổng /54 | 9 | 8 | 12 | 24 | 27 | 45 |

- Trong P2, A2−B1: static +0,50 [0,17;0,83]; OSPF +0,33 [0;0,67]; path +0,33 [0;0,67]. Gộp +0,39 [0,17;0,61], 7/11/0, p=0,016.
  B1/A1/A2 có đầu vào vòng 0 trùng byte (18/18 ca).
- P2−L1 (mô tả): B1 gộp +0,28 [0,11;0,50], 5/13/0, p=0,06; A2 gộp +0,61 [0,39;0,83], 11/7/0, p=0,001.
- **Khác holdout:** ở holdout B1 không đổi P1→P2, còn ở eval riêng prompt đã đưa B1 từ 9 lên 24/54. Câu "cải thiện đến từ
  phản hồi, không đến từ prompt" chỉ đúng cho holdout. P2 được thiết kế sau khi xem lỗi eval nên phần tăng trên eval có thể
  do khớp với eval.
- Lệch cần công bố: L1 chấm ECMP là E và dừng quỹ đạo, P2 dùng ECMP v2. Bỏ E khỏi mẫu số, A2 P2−L1 còn +0,53 (15 ca).

### B2. ABL-noNH (8 ca holdout) — `results/ablation-nonh-vs-p2-20261226.json`

- A2 bỏ next hop 21/24, A2 P2 24/24, A2 P1 3/24, B1 P2 3/24. noNH−P2: static 0 (4/4 bằng); path −0,25 [−0,75;0] (0/3/1).
- Theo cách đọc khai báo trước (phụ lục 1e): gần P2 ⇒ lợi ích chủ yếu do **định vị** (router lệch + nút kế tiếp), không phải do
  đưa sẵn địa chỉ. Không chứng minh được tương đương với n=8.
- Ca duy nhất kém: `extension_path_regression_01` 0/3. Model biết R2 phải đi R3 nhưng ghi next hop 10.0.13.2 (địa chỉ R3 trên
  link R1–R3, không nối trực tiếp R2) thay vì 10.0.23.2. Lỗi chọn nhầm địa chỉ của đúng router.
- Chi phí path tăng: 2,08 so với 1,25 vòng sửa/quỹ đạo.

### B3. eBGP eval gộp 3 lượt (6 ca, L2 gần đáp án, hậu kiểm) — `results/eval-ebgp-pooled-20261226.json`

- B1 = A1 = A2 = 15/18; A2−B1 = 0 [−0,33;0,33], 1/4/1. **0 repaired_pass**: vòng sửa không cứu được ca nào.
- Chênh lệch theo ca là nhiễu của vòng 0: cùng message + options nhưng model ra hai cấu hình khác nhau
  (`_01`: 536429d5 pass / d78d7bc4 fail; `_06`: a8b5f9ea pass / 087cc324 fail). Temperature 0 không tất định trên máy này.
- `guard_stops=1` ở mỗi run: `ebgp_prefix_01--A1--0`, 3 lần sửa liên tiếp `codec_rejected` làm yêu cầu vòng 4 trùng byte yêu
  cầu vòng 3; runner dừng (`repeated_request`), không gọi model, tính fail. Đúng thiết kế, không phải lỗi hạ tầng.

### B4. OSPF — `results/ext2-tri-ospf-20261226.json`, `results/ospf-cost-dev-20261226.json`

- P2-triOSPF (5 ca chưa model nào thấy): B1 3/15, A1 3/15, A2 10/15. A2−B1 +0,47 [0,20;0,80], 4/1/0, p=0,125.
- Phản hồi cost, kiểm định: 9/15 so với 10/15; −0,07 [−0,40;0,33], 1/2/2 ⇒ **không có bằng chứng giúp**. Dev (mô tả): 8P/3F/1E;
  `ospf_08` 2/3 so với 0/1, `ospf_04` vẫn 0/3.
- Nguyên nhân (`results/ospf-round-diagnostics-20261226.json`): vòng sửa A2 bị FRR từ chối cú pháp 16/36 (P2) và 19/30 (có bảng
  cost); 14/16 và 19/19 vòng đó có lệnh `ip ospf cost` nằm **ngoài khối interface** (vd. trong `router ospf`, có khi kèm `eth2`).
  Model đã muốn đổi cost nhưng không biết đặt lệnh ở đâu; bảng cost không nói điều này. P2-eval24: 19/48, 16 vòng cùng lỗi.
- Vòng 0 của OSPF gần như bỏ qua yêu cầu đường đi: 19 ca (eval, holdout, dev, mới) cho cùng **một** cấu hình 22aa7d98, trừ
  một biến thể ở `extension_ospf_08`. Vì vậy pass vòng 0 chỉ xảy ra ở ca không đi vòng.
- Hướng sửa khả dĩ (chưa làm, phải là bản mới + dev + ca chưa thấy): phản hồi cú pháp nói rõ lệnh phải nằm trong `interface`.

### B5. Chẩn đoán environment_error

- `extension_six_static_06--A2` (3/3 lượt, vòng 1, cùng cấu hình 4903963b): R6 có hai route tới 192.168.1.0/24, qua R1 (tới được)
  và qua R5 (R5 → R2, R2 không có route tới đích → rơi). Luồng H3→H1: Batfish `reachability` pass, lab nhận 0 gói → bất
  đồng → E. ECMP v2 không áp vì check lab là reachability, không phải "multipath detected". Cả hai tool đều kết luận
  cấu hình fail tổng thể. Giữ E; hệ quả là A2 bị dừng ở vòng 1/5.
- `evaluation_ospf_06` B1--1, A1--1: cấu hình 22aa7d98 giống hệt các lượt khác (không có cost, đường thẳng rẻ hơn). Lab ở hai lượt
  này thấy H2→R2→R3→R1, nhiều lượt khác thấy R2→R1, một lượt thấy cả hai. Suy luận: lab đo khi OSPF chưa ổn định hẳn;
  chưa kiểm bằng thí nghiệm riêng. Giữ E.
- `evaluation_ospf_03--A2--0` vòng 4: bất đồng cùng loại (`traffic:0:path`: lab pass, Batfish fail). `evaluation_ospf_06--A2--2` và
  `extension_ospf_08--A2--2` (cost-dev): lượt bị ngắt do mất điện/máy sập.
- Không vòng OSPF nào fail **chỉ** vì hết giờ hội tụ, nên timeout hội tụ không tự làm mất pass nào.

### B6. Mạng 6 router: P2 và đối chứng P1 — `results/ext2-six-p2-20261227.json`, `results/ext2-six-p2-vs-p1-20261228.json`

| Lượt pass/18 | P2 B1 | P2 A1 | P2 A2 | P1 A2 |
|---|---|---|---|---|
| static | 0 | 0 | 3 (3E) | 0 |
| path | 0 | 0 | 10 | 0 |
| tổng /36 | 0 | 0 | 13 | 0 |

- Trong P2, A2−B1: static +0,17 [0;0,50], 1/5/0, p=1; path +0,56 [0,17;0,89], 4/2/0, p=0,125; gộp +0,36 [0,11;0,61],
  5/7/0, p=0,0625.
- A2 P2 so với A2 P1: đúng các con số trên, vì P1 cũng 0/36. Đây là hiệu ứng **gộp** của prompt và phản hồi: P1 chỉ chạy A2
  (phụ lục 1i) nên không tách được. Riêng trong P2, B1 dùng cùng prompt mà vẫn 0/36, nên phần hơn B1 đến từ vòng sửa.
- P1-six-A2 đóng 28/12/2026: 36/36 lượt, 0 E.
