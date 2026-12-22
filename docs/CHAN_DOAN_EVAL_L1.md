# Chẩn đoán Eval L1 (2026-12-21)

Phạm vi: `runs/fresh-choice-eval_l1-20261212-01` (Qwen2.5-14B, mức gợi ý L1, 18 ca eval static/OSPF/path,
162 trajectory, 285 call). Chỉ đọc bằng chứng đã lưu; không gọi model, không chạy lab. Đây là
**chẩn đoán sau khi chạy**, không dùng để chỉnh prompt hay chọn phiên bản (giao thức khóa ở
`docs/GIAO_THUC_DANH_GIA.md`). Mọi thay đổi dựa trên phát hiện dưới đây phải là hàng thí nghiệm mới,
khai báo trước, và không được chạy lại hàng M1-L1.

## 1. Metric bắt buộc của đề A1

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

## 2. Vì sao A1/A2 dừng ở `cycle`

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

## 3. Phát hiện chính: dev và eval lệch phân phối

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

## 4. Environment error (14/162)

| Nguyên nhân | Số | Phương pháp |
|---|---|---|
| Lab gặp ECMP (`multipath detected`): grader không chứng minh được mọi nhánh | 10 | A2 |
| Container lạ trên máy (isolation fail) | 1 | A2 |
| Lệnh stop giữa lúc sinh (`operation_blocked`) | 2 | B1, A1 |
| Máy sập (`interrupted_attempt_retained`) | 1 | A2 |

- Ở các lượt ECMP đã xem (static_02), Batfish báo đường sai, nên đó nhiều khả năng là fail thật.
- Phân tích hiện tại tính E là không pass (cận dưới).
- Chấm lại offline bằng grader v2 phải khai báo trong phụ lục trước, và chưa làm.

## 5. Hướng tiếp theo (mỗi hướng là một hàng mới, khai báo trước, thử trên dev trước)

1. **Bổ sung ca dev có đường vòng.** Đây là sửa bộ dev, phải công bố là thay đổi sau khi thấy eval.
2. **Phản hồi kèm phản ví dụ và gợi ý cơ chế** (cost, next-hop) cho A2.
3. **Nhiều ứng viên** (temperature > 0) để tránh lặp câu trả lời cũ.

Các hướng này không thay thế hay chạy lại hàng M1-L1.

## 6. Eval L0 (path, không có bảng liên kết router) — 2026-12-22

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
