# Chẩn đoán campaign fresh-choice-dev-20261207-01

Ghi nhận 2026-12-08. Chỉ đọc: không gọi model, không chạy lab, không đổi grader,
primary hay hash đã khóa. Mọi kết quả âm được giữ. Campaign dùng Qwen2.5 7B,
chỉ trên dev; đây là mở rộng (Y32), không thay cam kết 4B của proposal.

Nguồn: `runs/fresh-choice-dev-20261207-01/{summary,state,manifest}.json`,
`trials/*/round-*`, `docs/codex_history/fresh_choice_run.log`,
`ops/run_fresh_choice_dev.py`, `src/a1_intent_routing/{bgp_plan,bgp_fresh_choice,fresh_choice_controller}.py`.

## 1. Đối chiếu summary / state / log

| Mục | summary.json | state.json | log | Kết luận |
|---|---|---|---|---|
| Trajectory hoàn tất | 72 | 72 | 72 | khớp |
| Call đã gọi | 178 | 178 | 178 dòng | khớp |
| pass / fail / env_error | 18 / 54 / 0 | 18 / 54 / 0 | 18 pass | khớp |
| static B1/A1/A2 | 6/6/6 pass | 6/6/6 | 18 pass | khớp |
| Token đo thật | 461.463 in / 148.747 out, 0 call thiếu | — | — | khớp |

Hai điểm cần chỉnh so với cách mô tả ban đầu:
- eBGP có 77/78 vòng `codec_rejected`, không phải mọi vòng. Ngoại lệ:
  `dev_ebgp_prefix_02--B1--0` (IR hợp lệ, `fresh_valid_parent_bootstrap`, rồi fail ở `syntax_checker`).
- Có 4 `codec_rejected` ngoài eBGP, đều ở A2 (OSPF01 rep0 và rep2, OSPF02 rep2,
  path02 rep2): `statement outside allowed configuration policy: daemon|router-id`.
  Tổng 81 = 77 + 4. Terminal của OSPF/path là `stagnated` (lý do vòng cuối `cycle`).

## 2. Mẫu codec_rejected (eBGP)

| Mẫu | Đường dẫn dưới `trials/` | Kết quả |
|---|---|---|
| B1 vòng đầu | `dev_ebgp_prefix_01--B1--0/round-0/{raw-response,result}.json` | `Undefined policy ID` tại `$.devices.0.peers.1.export` |
| A1 sửa | `dev_ebgp_prefix_01--A1--0/round-1` | cùng lỗi, raw giống vòng 0 |
| A2 sửa | `dev_ebgp_prefix_01--A2--0/round-1` | cùng lỗi, raw giống vòng 0 |

- Output qua schema JSON (`raw_ir_schema_valid=true`, `done_reason=stop`, ~1290 token, không bị cắt).
  Ca 01 định nghĩa 3 policy nhưng có 11 binding trỏ `H4`–`H6-Policy`; ca 02 dùng chuỗi `all`.
  Ca 01: 39/39 vòng, ca 02: 38/38 vòng bị từ chối cùng một lỗi.
- Mã từ chối: `src/a1_intent_routing/bgp_plan.py:63`, bắt ở `ops/run_fresh_choice_dev.py:388-392`.
- Kết luận: codec đúng, model sinh sai thật. Contract thiếu hướng dẫn: `import`/`export` chỉ là
  `{"type":"string"}`, và `prompts/bgp-fresh-host-source-v1.txt` không nói binding phải là ID đã khai báo hay `none`.
- Lỗi hệ thống thứ hai: khi vòng 0 bị từ chối thì không có parent/candidate, `trial['seen']` rỗng,
  nên vòng 1–5 của A1/A2 có `messages_sha256` giống hệt nhau. 48/60 call sửa là bản sao
  của call trước (~245k token), nên "30 lần sửa" không phải 30 cơ hội độc lập.

## 3. Mẫu syntax fail (OSPF/path) và so với hybrid

| Mẫu | Đường dẫn |
|---|---|
| OSPF02 B1 vòng đầu | `trials/dev_ospf_02--B1--0/round-0` |
| Path02 B1 vòng đầu | `trials/dev_path_regression_02--B1--0/round-0` |
| Hybrid đã pass | `runs/dev-hybrid-20261124-02/trials/dev_ospf_02--A1--0/round-2` |

- Cả hai mẫu fail: `router ospf 1` → `% OSPF is not running in instance mode`. OSPF02 còn bỏ `ip address`.
- 36/36 vòng đầu OSPF/path có lỗi này; 47/52 vòng syntax cũng vậy.
- Fresh-choice dùng `prompts/frr-system-v1.txt` (538 ký tự, không có grammar, prompt của primary).
  Hybrid dùng `prompts/frr-system-v4-explicit-policy.txt` (2845 ký tự, có "OSPF uses the default process: `router ospf`").
- Nhiễu chưa tách: input structured thay `intent` tiếng Việt, và `num_predict` 4096 so với 3072.
  Chưa có ablation, nên chưa chứng minh nhân quả.

## 4. Bằng chứng cycle byte-identical

- 24/24 vòng `cycle` (OSPF A1 6, A2 6; path A1 6, A2 6) có raw giống hệt một vòng trước,
  nên chuẩn hóa trước khi hash không đóng vai trò (`run_fresh_choice_dev.py:372-376`).
- Feedback A1 và A2 khác nhau thật: A1 là literal `FAIL` (4 ký tự), A2 là JSON ~3,5k ký tự có
  `rejected_statements: router ospf 1` và dòng "not running in instance mode". Ví dụ:
  `trials/dev_ospf_02--A1--0/round-1/payload.json` và `trials/dev_ospf_02--A2--0/round-1/payload.json`.
- Qwen2.5-7B ở temperature 0 vẫn trả cùng output. Đây là kết quả âm hợp lệ về tự sửa.
- Ba lượt lặp ở seed 539 gần như trùng nhau, nên không phải ba mẫu độc lập.

## 5. Model và context

| Chạy | Model | num_ctx | num_predict | Prompt |
|---|---|---|---|---|
| Primary VN 216 + structured 288 | `qwen3:4b-instruct-2507-q4_K_M`, `0edcdef3…` | 8192 (server 4096 bị request ghi đè) | 2048 | `frr-system-v1` |
| Hybrid dev | `qwen2.5:7b-instruct-q4_K_M`, `845dbda0…` | 12288 | 3072 | `frr-system-v4-explicit-policy` |
| Fresh-choice dev | cùng 7B | 12288 | 4096 | v1 (static/OSPF/path), `bgp-fresh-host-source-v1` (eBGP) |

Hệ quả: proposal cam kết 4B, context 4096. Primary đúng model nhưng context thực 8192,
cần nêu trong báo cáo. Các campaign 7B chỉ là dev, không so trực tiếp với primary.
Chưa chạy contract fresh-choice trên 4B.

## 6. Đề xuất S1–S3 (đã duyệt kế hoạch, chưa triển khai)

- S1: chặn vòng sửa lặp khi codec từ chối. Nếu request sửa trùng `messages_sha256` đã gửi thì
  dừng `stagnated`, không gọi model. Thêm prompt `bgp-fresh-host-source-v2.txt` (binding là ID
  đã khai báo hoặc `none`). A2 nêu các ID chưa định nghĩa; A1 giữ `FAIL`.
  Kiểm chứng offline: replay 77 raw đã lưu qua codec, test guard, test parity B1/A1/A2.
  Rủi ro: là phương pháp mới, cần version và campaign riêng, chỉ dev, đóng băng hash trước eval,
  không chọn bản bằng 24 ca eval.
- S2: ablation prompt grammar (`v3`/`v4`) cho OSPF/path trên dev, tách khỏi input mode.
  Kiểm chứng offline: so hash prompt với `prompts/manifest.json`, đo token bằng guard.
  Rủi ro: không so trực tiếp được với primary dùng v1; nếu chọn cho eval phải đóng băng trước.
- S3: ghi nhận phạm vi vào `docs/progress.md`, `README.md`, `docs/YEUCAU_DOAN.md` (Y01, Y22, Y32):
  fresh-choice là chẩn đoán dev 7B, không phải 4B cam kết; lỗi eBGP là liên kết ID chứ không phải năng lực sửa.
  Rủi ro thấp.

## 7. Việc bị Auto mode chặn

Khi bắt đầu S1, hai lệnh ghi file bị Auto mode từ chối: tạo `prompts/bgp-fresh-host-source-v2.txt`
và `src/a1_intent_routing/fresh_choice_v2.py`. Không có file nào được tạo hay đổi, và không tìm cách vòng qua.

Lý do kỹ thuật cần lưu ý: `runs/fresh-choice-dev-20261207-01/manifest.json` khóa hash của
`ops/run_fresh_choice_dev.py`, `ops/prepare_fresh_choice_dev.py`, `bgp_fresh_choice.py`,
`fresh_choice_controller.py`, `bgp_plan.py`, `prompts/frr-system-v1.txt`, `prompts/bgp-fresh-host-source-v1.txt`
và các test fresh-choice. Sửa trực tiếp các file đó làm vỡ kiểm tra drift của campaign đã đóng.
S1/S2 vì vậy phải dùng file mới (prompt `-v2`, module và test mới), giữ nguyên file cũ.
Runner v2 để chạy campaign mới nằm ngoài S1–S3 và cần quyết định riêng, cũng như mọi lần chạy 7B/4B hoặc lab.
