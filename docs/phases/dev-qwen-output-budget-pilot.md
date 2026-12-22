# Thí nghiệm output budget trên dev — kết quả 2026-11-11

**Đã hoàn tất đúng bốn trajectory A1/structured, tổng 24 lần sinh. Cả bốn fail
ở FRR syntax; không tới Batfish/lab. Không output nào bị cắt ở cả hai budget.**
Control mới không tái hiện lỗi CUT lịch sử, nên chưa kiểm chứng được giả thuyết
3072 làm giảm cắt output. Một repeat chỉ cho kết luận thăm dò; chưa có căn cứ nâng
mặc định khỏi 2048. Không sửa prompt/model/oracle hoặc chạy thêm thí nghiệm.

Đối chiếu máy đọc được: [comparison.json](../../runs/dev-qwen-output-budget-review-20261111-01/comparison.json),
bao gồm 24 record/payload/raw, 12 cặp vòng tương ứng, metrics, restore và hash log.
Artifact hai nhánh được giữ nguyên.

## Kết quả theo ca × budget

Round đánh số từ 0. Parse đạt nghĩa JSON đầy đủ được materialize thành candidate;
syntax đạt nghĩa vượt syntax checker chung. `—` không có vòng đạt; NR chưa tới,
không phải pass/fail của Batfish/lab. Tất cả dừng `repair_budget_exhausted` sau
initial + 5 repair, không phải lỗi hạ tầng.

| Ca / A1 structured | Budget | Calls | length/calls | Parse đầu / syntax đầu | Batfish / lab | Cuối | Artifact |
|---|---:|---:|---|---|---|---|---|
| dev_ebgp_prefix_01 | 2048 | 6 | 0/6 | 0 / — | NR / NR | fail | [summary](../../runs/dev-qwen-output-budget-2048-01/dev_ebgp_prefix_01-A1-0/summary.json) |
| dev_ebgp_prefix_02 | 2048 | 6 | 0/6 | 0 / — | NR / NR | fail | [summary](../../runs/dev-qwen-output-budget-2048-01/dev_ebgp_prefix_02-A1-0/summary.json) |
| dev_ebgp_prefix_01 | 3072 | 6 | 0/6 | 0 / — | NR / NR | fail | [summary](../../runs/dev-qwen-output-budget-3072-01/dev_ebgp_prefix_01-A1-0/summary.json) |
| dev_ebgp_prefix_02 | 3072 | 6 | 0/6 | 0 / — | NR / NR | fail | [summary](../../runs/dev-qwen-output-budget-3072-01/dev_ebgp_prefix_02-A1-0/summary.json) |

| Ca | Budget | Input tokens | Output tokens | LLM API (s) | Verifier (s) | Tổng trial (s) |
|---|---:|---:|---:|---:|---:|---:|
| dev_ebgp_prefix_01 | 2048 | 20604 | 11749 | 1087.05 | 4.51 | 1092.29 |
| dev_ebgp_prefix_02 | 2048 | 20531 | 11647 | 1060.02 | 4.49 | 1065.22 |
| dev_ebgp_prefix_01 | 3072 | 17897 | 8474 | 662.98 | 4.52 | 668.51 |
| dev_ebgp_prefix_02 | 3072 | 21081 | 12307 | 1140.66 | 4.47 | 1145.82 |

Token/thời gian cộng dồn cả sáu vòng của từng trajectory. Tổng trial là
trial_total_seconds đo thực, gồm setup trial; không bao gồm restore cuối nhánh.
Không suy chi phí/latency là hiệu ứng nhân quả riêng của cap từ một lượt chạy.

## So các vòng tương ứng

Ô token/giây là output token / LLM API seconds của đúng vòng, không phải cumulative.
Mọi vòng đều parse pass, FRR syntax fail. Mỗi dòng so hai round cùng số, không giả
rằng chúng nhận cùng candidate/repair input.

| Ca | Round | 2048: output / LLM s | 3072: output / LLM s | Messages giống nhau? |
|---|---:|---|---|---|
| dev_ebgp_prefix_01 | 0 | 1959 / 149.31 | 1524 / 103.80 | Có (request chỉ khác cap) |
| dev_ebgp_prefix_01 | 1 | 1958 / 198.76 | 1390 / 114.61 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_01 | 2 | 1958 / 181.48 | 1390 / 112.20 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_01 | 3 | 1958 / 182.95 | 1390 / 111.06 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_01 | 4 | 1958 / 188.56 | 1390 / 110.74 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_01 | 5 | 1958 / 186.00 | 1390 / 110.57 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_02 | 0 | 1942 / 134.61 | 2052 / 141.46 | Có (request chỉ khác cap) |
| dev_ebgp_prefix_02 | 1 | 1941 / 184.64 | 2051 / 201.83 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_02 | 2 | 1941 / 183.76 | 2051 / 199.90 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_02 | 3 | 1941 / 183.58 | 2051 / 199.28 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_02 | 4 | 1941 / 183.92 | 2051 / 199.25 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |
| dev_ebgp_prefix_02 | 5 | 1941 / 189.51 | 2051 / 198.95 | Không: assistant của vòng trước khác; initial và FAIL vẫn giữ |

Hai manifest bằng nhau sau khi chuẩn hóa đúng hai giá trị num_predict và reserve.
Cùng evaluator/source hash, input/prompt/template, model/digest, context 8192,
sampling/seed 539, case order BGP01→BGP02, repeat 1, repair budget 5 và evidence
reference/fault. Đã kiểm 24/24 request truyền đúng budget trong initial lẫn repair;
20 message repair đều literal FAIL. Loaded-model digest khớp manifest.

24/24 record có within_budget=true, API prompt_eval_count khớp tokenizer local,
actual_context_length=8192, reserve đúng budget. Treatment input lớn nhất 3857;
sau reserve 3072 + margin 64 còn ít nhất **1199 token**, không có context block,
không tăng context. Cả 24 output done=true, done_reason=stop, JSON đầy đủ.

### BGP02: không tái hiện CUT ở control, chưa xác nhận lợi ích cap

- Control 2048: output r0=1942, r1–r5=1941 token, đều stop; khác v2-03 lịch sử
  A1/A2 từng length ở 2048. Không được lấy 6/6 CUT cũ so với 0/6 mới rồi quy hết
  cho treatment, vì control mới cũng đã 0/6.
- Treatment 3072: r0=2052, r1–r5=2051, vượt cap cũ nhưng hoàn chỉnh; các response
  khác control, không phải bản control được nối thêm token. Cả hai nhánh parse
  pass ngay r0 nhưng đều chặn tại vtysh_parser (exit 2), chưa tiến tới daemon load,
  protocol scope, Batfish hay lab intent.
- Control lặp `no bgp ebgp-requires-ibgp`, neighbor `ebgp-multipath` và
  `ebgp-requires-ibgp` không được FRR chấp nhận; treatment có biến thể mới
  `no bgp ebgp-restart`/neighbor `ebgp-restart` cùng `ebgp-multipath`.
- Treatment tăng tổng output **5,7%** (11647→12307) và tổng trial **7,6%**
  (1065,22→1145,82 s), nhưng không cải thiện bước đạt tới/kết quả cuối.

Evidence trực tiếp:
[control syntax r0](../../runs/dev-qwen-output-budget-2048-01/dev_ebgp_prefix_02-A1-0/round-0/evaluation/syntax/syntax-result.json),
[treatment syntax r0](../../runs/dev-qwen-output-budget-3072-01/dev_ebgp_prefix_02-A1-0/round-0/evaluation/syntax/syntax-result.json).
Các round 1–5 từng nhánh giữ nguyên output giống byte, lặp lỗi này.

### BGP01: không thêm lỗi hạ tầng, vẫn sai cú pháp

Không CUT ở cả hai nhánh. Control chứa `no bgp ebgp-requires-ibgp`; treatment
đổi thành `no bgp ebgp-requires-external`, vẫn kèm `ebgp-multipath` bị FRR từ chối.
Đây là biến thể lỗi cú pháp, không phải tiến bộ semantic hoặc environment_error.
Không có candidate được áp lên lab. Output treatment ngắn hơn **27,9%**
(11749→8474 token), tổng trial giảm **38,8%** (1092,29→668,51 s). Lượt này không
thấy tăng chi phí cho BGP01, nhưng nội dung response thay đổi và thứ tự nhánh cố
định; không thể kết luận cap lớn tự làm model nhanh/rẻ hơn. Output r1–r5 trong
mỗi nhánh đều giống byte.

## Lifecycle, bảo toàn và kết luận

Hai restore.json đều dẫn tới Session `status=pass`, source_files_unchanged=true,
khôi phục triangle3 static base; console và Session six-destroy xác nhận dọn
sixrouter. Đây là **lifecycle smoke**, không thay cho intent verification: không
candidate nào vượt syntax để chạy Batfish/lab. Không có operational failure mới;
điểm chặn đầu tiên của mọi candidate là vtysh_parser và unsupported FRR commands.

- [Restore control](../../runs/dev-qwen-output-budget-2048-01/restore.json)
- [Restore treatment](../../runs/dev-qwen-output-budget-3072-01/restore.json)

Đã đối chiếu source hiện tại với manifest: giữ cùng grader trong cả hai nhánh.
Hash bảo vệ xác nhận v2-03, prompt/config/oracle và Git index không đổi; không
sửa raw run, không resume/retry, không chạy evaluation/commit/push khi đọc kết quả.
Chỉ cập nhật tài liệu và kết quả dẫn xuất; diff check đạt.

**Đề xuất: chưa đủ dữ liệu chọn budget tốt hơn; tạm giữ mặc định 2048.** Thí nghiệm
không chứng minh 3072 giảm CUT vì control không tái hiện CUT, và 3072 cũng không
vượt nút thắt cú pháp FRR. Nếu khảo sát tiếp phải giữ tính thăm dò, tách biến thiên
response khỏi hiệu ứng budget và công bố một repeat; không chọn 3072 chỉ vì một
response dài hơn 2048 vẫn đóng JSON. B0/SyNET, ECMP/all_paths và tập evaluation
vẫn ngoài thí nghiệm này.

## Chuẩn bị đã hoàn thành (lịch sử trước lượt chạy)

## Override và tính tái lập

`run_benchmark.py --output-budget N` tạo bản sao settings của run, thay
`options.num_predict` và reserve metadata tương ứng. Không sửa
`configs/experiment-v2.json`. Caller không dùng flag giữ nguyên default 2048.
Manifest vẫn schema 2, cùng các field cũ; budget hiệu lực được ghi tại
`settings.options.num_predict` và `settings.context_policy.reserve_output_tokens`.
Default và override=2048 tạo manifest giống nhau với cùng code/input.
Hai manifest dry-run 2048/3072 chỉ khác hai giá trị cap/reserve đó.

Không nới kiểm tra resume: resume scratch cùng manifest/budget được chấp nhận,
đổi budget bị từ chối. Run lịch sử vẫn đọc được; resume bằng source đã đổi vẫn
bị manifest hash mismatch như quy tắc cũ. Không resume pilot cũ để thử tương thích.

Bốn tests tập trung xác minh default/copy isolation/invalid values, manifest/schema,
resume và budget truyền qua model_request rồi cả initial + 5 repair payload.
66 unit/contract tests đạt. ContextGuard dùng reserve từ payload thực và chặn
trước generation nếu input + output reserve + 64 vượt 8192; không tăng context.

## Preflight đã thực hiện

Evidence: `runs/dev-qwen-output-budget-preparation-20261111-01/`.

- Khóa lab khả dụng, không thấy runner khác; project triangle3 đang chạy,
  sixrouter không chạy. Batfish component version trả lời đúng.
- Ollama ban đầu connection refused, giữ lỗi trong `preflight.json`; đã start
  launcher local hiện có, không install/pull/sinh output. `service-ready/` xác
  nhận version, model digest, quantization/license và template pin.
- Tokenizer local kiểm fresh initial và initial/repair đã lưu của đúng hai ca
  A1: cả hai budget đều vừa. Input lớn nhất 3855 token; cap 3072 + margin 64
  còn dư ít nhất 1201 token. Đây là kiểm payload lịch sử, chưa bảo đảm candidate
  dài mới vẫn vừa; từng payload sửa thật sẽ được guard đo và lưu trong record.
- Hai output thật `runs/dev-qwen-output-budget-2048-01` và
  `runs/dev-qwen-output-budget-3072-01` chưa tồn tại. Sudo yêu cầu mật khẩu.

## Lệnh Terminal đã chuẩn bị

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash runs/dev-qwen-output-budget-preparation-20261111-01/run-in-terminal.sh
```

Script đã kiểm `bash -n`, gọi interpreter `runs/batfish-venv/bin/python` và CLI
thật với `--output-budget 2048` rồi `3072`, đúng hai ca/A1/structured/repeat 1.
Cả hai dùng `runs/dev-acceptance-v2-03/references` và
`runs/dev-acceptance-v2-03/faults/summary.json`. Mỗi run không ghi đè, giữ console
log riêng; exit 1 do candidate fail vẫn tiếp tục nhánh sau. Sau mỗi nhánh, kiểm
results đủ hai ca, budget/context trong manifest và mọi request/record, cùng
restore Session pass. Infrastructure/coverage error hoặc restore không đạt sẽ
dừng chuỗi, giữ nguyên output; không retry tự động.

Reset/deploy candidate dùng evaluator chung sau syntax gate; cuối mỗi nhánh
runner destroy sixrouter rồi khôi phục triangle3 static base theo quy trình
hiện có. Evidence reset/intent được lưu tách trong từng round; restore.json dẫn
tới lifecycle Session summary. Chưa có bằng chứng lab/model mới cho tới khi
người dùng chạy script và báo hoàn tất.


Các mô tả “chưa generation/chờ sudo” trong phần chuẩn bị là lịch sử; kết quả thật và kết luận hiện tại nằm ở đầu báo cáo.
