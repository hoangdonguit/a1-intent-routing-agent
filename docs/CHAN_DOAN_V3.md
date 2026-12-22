# Chẩn đoán path/eBGP (run -04) và thay đổi v3 — 2026-12-09

Chỉ đọc `runs/fresh-choice-dev-v2-treatment-20261208-04/trials/*/round-*/{record,result,payload}.json`; 0 model, 0 lab. Chỉ dev.

## Path (18 trajectory: B1/A1/A2 × 2 ca × 3 lượt)
- Round 0: 18/18 `protocol_scope` (`allowed_protocols=["static"]`, quan sát `router ospf`, dòng 15 trên R1–R3). Candidate còn sai thêm: next-hop không kề (vd. R1 → mạng qua địa chỉ của router không nối trực tiếp) nên ngay cả khi bỏ OSPF vẫn có lỗi đường đi.
- **Giả thuyết "prompt v4/v5 thiên OSPF" không đứng vững một mình:** control v1 (không có grammar) cũng viết `router ospf` ở 6/6 B1 round 0 của path (`runs/fresh-choice-dev-20261207-01/trials/dev_path_regression_0{1,2}--B1--*/round-0/configs`). Còn lại đúng một phần: v5 đưa khối OSPF/eBGP vào prompt cho tác vụ static và không nói `allowed_protocols` ràng buộc giao thức.
- Vòng sửa: A1 nhận literal `FAIL`; A2 nhận đúng lỗi (`expected ["static"], observed ospf, line 15`) nhưng 9/12 trajectory sửa trả lại output byte-identical ở vòng sửa đầu → `cycle` (`.../dev_path_regression_02--A2--0/round-1`). Ngoại lệ: `dev_path_regression_01--A2--*` round 1 bỏ OSPF (protocol_scope pass) nhưng fail path (`lab_ping_tester`/`batfish_verifier`: đi `H1-R1-R3-R2-H2` thay vì `H1-R1-R2-H2`); round 2 model **thêm lại** `router ospf` (feedback path không nhắc giao thức; payload sửa chỉ chứa candidate gần nhất + feedback mới nhất), round 3 `cycle`.

## eBGP (18 trajectory)
- Round 0: 17/18 fail cùng một lỗi: `neighbor` trùng địa chỉ local (`neighbor_address_is_local`) trên liên kết R2–R5 (eth3–eth3, 10.6.7.0/30): R2 viết `10.6.7.1` (của chính nó), R5 viết `10.6.7.2` (của chính nó). Các liên kết khác đúng. 1/18 (`dev_ebgp_prefix_01--B1--0`) `codec_rejected` ("Expected IPv4 peer address").
- Prompt eBGP v2 không có quy tắc địa chỉ peer (v5 có câu này nhưng eBGP dùng prompt riêng).
- Vòng sửa eBGP dùng `ATOMIC_PROMPT` (`fresh_choice_controller.py`) với schema action, khác hợp đồng vòng 0: A1 `no_op` 6/6; A2 lặp `insufficient_evidence` (candidate vẫn fail syntax; thay đổi chỉ làm lệch số dòng), vài lượt `codec_rejected`/`cycle`. `neighbor_address_is_local` nằm trong `truncated_observation` của feedback A2 nhưng không kèm địa chỉ đúng nên model không sửa.

## Thay đổi v3 (tối đa 2, tổng quát, không chứa IP/ASN/ID/oracle)
1. `prompts/frr-system-v6-static-only.txt` cho `static` và `path_regression`: giao thức theo `allowed_protocols`; không có grammar OSPF/eBGP; next-hop là địa chỉ đầu kia của liên kết chung, không phải địa chỉ của chính router, không phải router không kề; đi theo `required_path` từng nút, cả chiều ngược. OSPF giữ v5.
2. `prompts/bgp-fresh-host-source-v3.txt` = v2 + quy tắc địa chỉ peer (đầu kia của liên kết, không phải địa chỉ của chính router).
Chưa thay đổi: feedback A1/A2, vòng sửa eBGP atomic, guard. Điều này giới hạn kỳ vọng: round 0 có thể cải thiện; vòng sửa nhiều khả năng vẫn yếu (7B, temperature 0, 9/12 trajectory path lặp byte-identical ngay vòng sửa đầu).

## Chưa kiểm chứng
Hiệu quả thật của v3 (cần model + lab). Static có thể hồi quy dưới v6 (v1 control 6/6) nên v3 chạy cả static. Control cho v3 = kết quả đóng: -04 (path, eBGP), v1 (static); không chạy lại. `control_reference` trong manifest runner ghi `frr-system-v1` theo mã v2 (không đổi được vì file khóa); control đúng nằm ở `ablation.prompts` của prep v3.

## Kết quả v3 (2026-12-09, `runs/fresh-choice-dev-v3-20261209-02/summary.json`) và v4
- static 3/6 mỗi phương pháp (v1: 6/6; `dev_static_02` 0/9: next-hop không kề). path 3/6 (-04: 0/6; `dev_path_regression_02` 9/9, `_01` 0/9). eBGP 0/6: lỗi địa chỉ chính mình hết, còn sai ASN và peer trên liên kết chord. 0 `repaired_pass`.
- v4 (offline, chưa chạy): static về v1, path giữ v6, A2 thêm finding next-hop advisory (`static_next_hop_feedback.py`). Replay trên run đã lưu: finding có mặt ở mọi candidate fail static/path của v3 nhưng cũng ở ứng viên pass → advisory, không phải nguyên nhân đã chứng minh.
- Kết quả v4 (`runs/fresh-choice-dev-v4-20261209-01/summary.json`): static 18/18 (về v1), path 9/18 (`_02` pass, `_01` fail). A2 path_01: next-hop sửa đúng kề nhưng sai router, rồi `cycle`.
- v5 (offline, chưa chạy): A2 thêm `path_deviation` (`path_deviation_feedback.py`); chỉ path.

- Kết quả v5 (`runs/fresh-choice-dev-v5-20261209-01/summary.json`): path 9/18 như v4 (B1/A1/A2 3/6 mỗi phương pháp; `_01` 0/9, `_02` 9/9), 0 `repaired_pass`. `path_deviation` có trong payload round 2 của `dev_path_regression_01--A2--0` (kèm `10.0.12.2`) nhưng model vẫn dùng `10.0.13.2` và làm hỏng route R2; round 3 `cycle`. Kết quả âm giữ nguyên; không thêm gợi ý nữa.

## v6 (2026-12-10, offline): router_links
- Lý do: `dev_path_regression_01--A2--0/round-2` có đủ địa chỉ trong feedback mà 7B vẫn dùng địa chỉ sai; lỗi eBGP gốc cũng là chọn nhầm địa chỉ/ASN. v6 đổi biểu diễn input thay vì thêm gợi ý vòng sửa: `router_links` = join công khai của topology (+ ASN công khai cho eBGP), không nói router nào cần route nào.
- Payload: path +407 token, eBGP +913 token (`runs/fresh-choice-dev-v6-prep-20261210-01/token-budget.json`); static/OSPF không đổi.
- Chưa kiểm chứng: hiệu quả thật (cần model + lab). Nếu vẫn ~0 thì giới hạn là cỡ model; thử 14B.

## Kết quả v6 và v7 (2026-12-10)
- v6 (`runs/fresh-choice-dev-v6-20261210-01/summary.json`): path 9/18 như v4/v5; eBGP 0/18 nhưng round 0 chỉ còn 1 lỗi `remote_as` (R3→R2) ở 18/18. `router_links` sửa gần hết lỗi tra địa chỉ; lỗi còn lại của path_01 là chọn sai router kế tiếp so với `required_path`.
- Vòng sửa eBGP: prompt atomic khóa không chỉ ra `put_peer` đổi `remote_as`; model dùng `set_peer_policy` → `insufficient_evidence`; kết hợp `put_peer`+`set_peer_policy` cùng peer → `codec_rejected` (overlap, `bgp_object_transaction.py`).
- v7 (offline, chưa chạy): thay prompt atomic lúc chạy bằng `prompts/bgp-atomic-repair-v2.txt` (chung A1/A2). Kỳ vọng thận trọng: A2 có thể sửa 1 lỗi duy nhất; A1 chỉ nhận `FAIL` nên vẫn có thể `no_op`.

- Kết quả v7 (`runs/fresh-choice-dev-v7-20261210-01/summary.json`): eBGP B1 0/6, A1 0/6, A2 3P/1F/2E (E: wifi tắt, máy sập điện). Nguyên nhân cải thiện: prompt sửa nêu `put_peer` đổi `remote_as`. A1 vẫn `stagnated` vì chỉ nhận `FAIL`. Giới hạn: 2 ca, một nhóm.

## v8 (2026-12-10, offline): 14B probe
- Mục đích: tách giới hạn cỡ model khỏi thiết kế trên `dev_path_regression_01` (7B: 0/9 ở v3–v6, mọi next-hop đã đúng địa chỉ, chỉ sai router kế tiếp so với `required_path`). Payload v6 giữ nguyên, chỉ đổi model sang `qwen2.5:14b-instruct-q4_K_M`. Một ca nên chỉ là probe.

- Kết quả v8 (`runs/fresh-choice-dev-v8-20261210-01/summary.json`): 14B pass 9/9 trên `dev_path_regression_01` ngay round 0 (B1/A1/A2 mỗi phương pháp 3/3) với payload v6 nguyên vẹn; 7B 0/9. Lỗi theo `required_path` là giới hạn cỡ model. Một ca, một nhóm: probe.

## v11 (L0, 14B, path+eBGP dev) — vì sao A1/A2 không sửa được eBGP (2026-12-11, dev only)
- Round 0, 6/6 trajectory B1: đúng MỘT lỗi, luôn ở R5 trên link chord R2–R5 (eth3, 10.6.7.0/30): model đặt peer R6 với địa chỉ 10.6.7.2 (địa chỉ của chính R5) hoặc remote_as 65006. Mọi peer/policy khác đúng.
- A2 round 1 (`dev_ebgp_prefix_01--A2--0/round-1`): finding `daemon_load` chỉ nói `neighbor_address_is_local` (local_interface eth3), không nêu neighbor đúng (R2, 10.6.7.1, AS 65002). Model sinh lại cùng `put_peer` sai (R6, 10.6.7.2, 65006) + `set_peer_policy` cùng peer → `codec_rejected` (overlap), dù prompt sửa v2 cấm kết hợp.
- A1 chỉ nhận PASS/FAIL nên không có thông tin để sửa: `insufficient_evidence` → `cycle`.
- Kết luận (chưa kiểm chứng ở eval): lỗi nằm ở thông tin phản hồi, không phải thiếu số vòng. Phản hồi A2 nêu lỗi nhưng không nêu giá trị đúng; 14B không tự suy ra từ topology ở tin nhắn đầu.
- Hướng thử (chỉ dev, nếu bạn đồng ý): bổ sung vào finding của A2 sự thật topology công khai của interface lỗi (neighbor router, neighbor_address, neighbor_asn). Đây là cùng loại thông tin với `router_links`; báo cáo phải nêu là gợi ý mạnh ở vòng sửa. A1 giữ nguyên PASS/FAIL.

## v12 (eBGP L0, 14B, A2 + peer_link_check) — kết quả âm (2026-12-11, dev only) `runs/fresh-choice-dev-v12-20261211-01/summary.json`
- 18/18 trajectory xong, restore pass: B1 0/6, A1 0/6 (13 vòng sửa), A2 0/6 (27 vòng sửa). Không cải thiện so với v11.
- Finding `peer_link_check` có mặt ở round 1 của A2 (3 finding, kèm danh sách link/neighbor/ASN đúng), nhưng 14B vẫn sinh `put_peer` sai (ví dụ R5→R2 với địa chỉ 10.6.2.2, vốn là đầu R3 của link khác) và action vô nghĩa (`set_peer_policy` cho peer H1/H2). Kết thúc `insufficient_evidence`/`codec_rejected`/`cycle`.
- Kết luận (dev): ở 14B, phản hồi có cấu trúc kèm sự thật topology vẫn không đủ để sửa eBGP trong định dạng atomic-action; thông tin đúng nằm trong prompt nhưng model không áp dụng được. Giữ kết quả âm; chỉ prompt L2 (câu binding) cho 18/18 ở round 0.

## M3 thang model, L2, 8 ca dev (2026-12-12; v13b 4B Qwen3, v13a 7B Qwen2.5; 14B = v9/v10) — dev only
`runs/fresh-choice-dev-v13b-20261212-01/summary.json` (72/72, 117 call, 12 guard_stop, restore pass); `runs/fresh-choice-dev-v13a-20261212-01/summary.json` (72/72, 122 call, 3 guard_stop, restore pass). pass/6 (B1, A1, A2):
| nhóm | 4B | 7B | 14B (v9/v10) |
|---|---|---|---|
| static | 0, 0, 0 | 6, 6, 6 | 6, 6, 6 |
| OSPF | 6, 6, 6 | 4, 3, 3 | 6, 6, 6 |
| eBGP | 0, 0, 0 | 1, 0, 0 | 6, 6, 6 (v10) |
| path | 3, 3, 6 | 3, 3, 3 | 6, 6, 6 |
- Tín hiệu duy nhất A2 > B1: 4B path_01, A2 3/3 `repaired_pass` ở round 1 nhờ finding `next_hop_check` (v4), B1 và A1 0/3. Chỉ 1 ca, 3 lượt gần giống nhau (temp 0): bằng chứng yếu.
- 4B eBGP: round 0 `codec_rejected` (Undefined policy ID) 18/18 → lỗi định dạng đầu ra, vòng sửa không cứu (guard_stop). 4B static 0/6 ở round 0 (fail intent).
- 7B: OSPF_02 B1 0/3, A1/A2 không cứu (6+7 vòng sửa, 0 pass); eBGP 1 pass (B1, dev_01 rep 0).
- Khác họ model (Qwen3 4B vs Qwen2.5 7B/14B): chênh lệch không chỉ do cỡ.
