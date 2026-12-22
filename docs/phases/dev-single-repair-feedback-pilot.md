# Pilot chẩn đoán một vòng sửa với cùng candidate — kết quả 2026-11-11

**Đã hoàn tất đúng bốn lần sinh, một lần sửa cho mỗi source × A1/A2.** Top summary
completed, first_error=null; cả bốn candidate mới fail, không lỗi hạ tầng và không
output bị cắt. Hai restore step đạt, integrity nguồn/code/tài nguyên khác đều giữ
nguyên. Không chạy lại hoặc ghi đè output khi đọc kết quả.

A1 giữ nguyên cả hai candidate. A2 thay đổi cả hai: BGP01 hết lỗi command gốc,
qua parser nhưng còn self-neighbor; BGP02 không sửa được self-neighbor dù feedback
đã truyền đầy đủ địa chỉ lỗi. **Có thay đổi candidate không đồng nghĩa sửa đúng.**
Đây là kết quả diagnostic một vòng, không phải benchmark A1/A2 đầy đủ.

Review dẫn xuất: [comparison.json](../../runs/dev-one-repair-feedback-review-20261111-01/comparison.json).
Nguồn/hash đã chọn trước ở phần chuẩn bị bên dưới; không đổi source sau khi xem
kết quả. `generation/round-0` là chỉ số local của lần sửa mới duy nhất.

## Case × feedback: kết quả thật

Parser và daemon load đếm số router pass trên sáu router. NR = chưa chạy, không
được tính pass. **Full syntax_checker 0/1 ở cả bốn nhánh** nên Batfish/lab intent
chưa được chấm. Cả bốn dừng `diagnostic_generation_limit`, không phải hết năm repair.

| Ca | Feedback | Lỗi gốc còn/hết | Candidate đổi | Parser | Daemon load | Batfish/lab | Cuối |
|---|---|---|---|---|---|---|---|
| BGP01 | A1 | Còn bốn họ command sai | Không, 0/6 file | 0/6 | NR | NR / NR | fail |
| BGP01 | A2 | Hết command sai được báo | Có, 6/6 file | 6/6 | 1/6 | NR / NR | fail |
| BGP02 | A1 | Còn toàn bộ self-neighbor | Không, 0/6 file | 6/6 | 1/6 | NR / NR | fail |
| BGP02 | A2 | Còn toàn bộ self-neighbor | Có, 2/6 file | 6/6 | 1/6 | NR / NR | fail |

| Ca | Feedback | Input/output tokens | LLM API (s) | Verifier (s) | Tổng engine (s) |
|---|---|---:|---:|---:|---:|
| dev_ebgp_prefix_01 | A1 | 3510 / 1545 | 147.24 | 0.75 | 148.31 |
| dev_ebgp_prefix_01 | A2 | 4917 / 1245 | 138.63 | 6.73 | 145.71 |
| dev_ebgp_prefix_02 | A1 | 3644 / 1677 | 154.79 | 6.92 | 162.04 |
| dev_ebgp_prefix_02 | A2 | 5382 / 1620 | 210.38 | 6.71 | 217.45 |

Tổng engine đo từ lúc vào trajectory (gồm context guard/generation/chấm), không
gồm model metadata preflight ngoài engine, setup toàn pilot và restore cuối.
A2 có nhiều input token hơn vì chứa errors; chi phí này phải giữ khi so loại
feedback. Một sample/nhánh và thứ tự A1→A2 cố định không đủ kết luận latency chung.

## Đối chiếu payload và tính công bằng

- Bốn call đúng kế hoạch, official_benchmark=false, không có vòng sinh initial
  mới hoặc repair thứ hai. Source bundle/hash khớp plan và artifact gốc ở cả hai
  nhánh từng ca; raw assistant nguồn trong message thứ ba giống byte.
- Actual request khớp prepared payload và request hash trong record. Hai payload
  của mỗi ca giống toàn bộ sau khi chuẩn hóa riêng message feedback cuối.
- A1 chỉ FAIL. A2 gửi đúng errors từ record source qua builder hiện có: BGP01
  6/6 lỗi parser, BGP02 5/5 lỗi load. So device/property/expected/observed/tool
  và evidence: không bị crop/drop, không bổ sung thông tin thủ công/IP peer đúng.
  Vậy BGP02 chưa sửa được lỗi **không thể giải thích bằng feedback bị mất chi
  tiết tại builder** trong lượt này.
- Prompt v2/hash khớp file ở cả bốn call; model/digest, sampling/seed, schema và
  options khớp plan, context thực 8192, output cap/reserve 2048. Token input API
  khớp tokenizer local, cả bốn within_budget, headroom thấp nhất 698 token.
- Bốn response đều done=true/reason=stop, JSON đủ sáu router và text candidate
  khớp response; không có lỗi cắt output/parse hoặc context budget.

## Lỗi đã sửa, lỗi còn lại và thay đổi ngoài đích

### BGP01 / A1

Sáu config giữ nguyên byte. `no bgp ebgp-requires-ibgp`, `no bgp
ebgp-requires-external`, `no bgp ebgp-restart`, `no ebgp-multipath` vẫn bị
vtysh_parser từ chối trên sáu router, exit 2. Không có evidence lỗi mới; các lỗi
load/intent phía sau chưa được chấm nên không được suy là đã hết.

### BGP01 / A2

Sáu config bỏ bốn họ command sai nói trên, và cả sáu router parser pass. Đồng thời
model bỏ cả dòng hợp lệ `bgp ebgp-requires-policy`, không chỉ các dòng FRR báo sai;
không suy hiệu lực policy runtime từ việc xóa dòng vì chưa chạy intent checks.

Daemon load nay báo self-neighbor trên R1/R2/R4/R5/R6, exit 13; R3 load pass.
Tám địa chỉ self-neighbor trên năm router **đã có nguyên trong source BGP01**,
không phát sinh do A2. Chúng chỉ lộ sau khi gỡ parser gate. Warning
`Specify remote-as or peer-group commands first` đi kèm activate sau khi FRR
đã từ chối tạo self-neighbor; không báo đó là một lỗi mới độc lập do đổi thứ tự
lệnh nếu chưa có bằng chứng. Candidate fail đúng ở daemon_load, không deploy lab.

### BGP02 / A1

Sáu config giữ nguyên. Parser 6/6 pass nhưng daemon load vẫn exit 13 trên cùng
R1/R2/R4/R5/R6. Sáu địa chỉ self-neighbor giữ nguyên; không sửa lỗi gốc.

### BGP02 / A2

Model chỉ xóa ba dòng neighbor, trên R1/R2; không xóa bất kỳ địa chỉ self-neighbor
nào được record báo. Tập sáu self-neighbor sau sửa **giống hệt nguồn**, cùng năm
router vẫn load fail exit 13. Không có lỗi FRR cú pháp mới được quan sát.

Đối chiếu topology công khai trong chính payload: hai dòng bị xóa là neighbor
của link router trực tiếp (R1 tới R6 và R2 tới R5); dòng còn lại trên R1 không
là peer trực tiếp. Đây là thay đổi ngoài đích và mất khai báo neighbor của hai
link, có nguy cơ làm thiếu yêu cầu eBGP nếu sau này vượt load. Không gán thành
kết quả fail của Batfish/lab vì các check đó chưa được chạy. Full diff và phân
loại peer theo topology, không dùng oracle, nằm trong comparison.json.

## Artifact từng nhánh

Tất cả link dưới đây là output thật sau đúng một lần sửa; record chứa errors,
metrics và context, evaluation chứa command evidence đầy đủ.

| Ca / feedback | Payload | Response | Record | Evidence chấm |
|---|---|---|---|---|
| dev_ebgp_prefix_01 / A1 | [request](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A1/generation/round-0/request.json) | [raw](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A1/generation/round-0/raw-response.json) | [record](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A1/generation/round-0/record.json) | [evaluation](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A1/generation/round-0/evaluation/result.json) |
| dev_ebgp_prefix_01 / A2 | [request](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A2/generation/round-0/request.json) | [raw](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A2/generation/round-0/raw-response.json) | [record](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A2/generation/round-0/record.json) | [evaluation](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_01-A2/generation/round-0/evaluation/result.json) |
| dev_ebgp_prefix_02 / A1 | [request](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A1/generation/round-0/request.json) | [raw](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A1/generation/round-0/raw-response.json) | [record](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A1/generation/round-0/record.json) | [evaluation](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A1/generation/round-0/evaluation/result.json) |
| dev_ebgp_prefix_02 / A2 | [request](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A2/generation/round-0/request.json) | [raw](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A2/generation/round-0/raw-response.json) | [record](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A2/generation/round-0/record.json) | [evaluation](../../runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A2/generation/round-0/evaluation/result.json) |

## Restore, kết luận và bước tiếp theo

[summary pilot](../../runs/dev-one-repair-feedback-01/summary.json) xác nhận:
completed, 4 call, first_error=null; protected_unchanged/code_unchanged/
other_resources_unchanged đều true. Hai lệnh restore exit 0, Session summary
six-destroy và triangle-reset đều pass, source_files_unchanged=true. Lab về
triangle3 static base; đây là lifecycle evidence, không phải intent pass.

Pilot cho thấy **tín hiệu hẹp của A2 ở lỗi command BGP01**: từ cùng candidate,
A2 gỡ được parser errors còn A1 lặp nguyên candidate. Ở lỗi self-neighbor BGP02,
A2 đã nhận đúng router/message/IP lỗi nhưng không sửa đúng đích; A1 cũng không
sửa. Không có full syntax/intent pass ở cả hai method, không có căn cứ tuyên bố
A2 tốt hơn A1 tổng quát hoặc thay kết quả benchmark bằng pilot này.

Bước tiếp theo nên điều tra mapping local IP/peer và cách model sử dụng lỗi
self-neighbor, **không sửa builder như thể nó đã làm mất dữ liệu**. Có thể thiết
kế một biến mới dựa trên thông tin topology công khai sau khi chốt giả thuyết,
nhưng phải giữ nguyên nguồn và không đưa đúng peer/oracle vào feedback. Lượt
này chỉ hoàn tất đối chiếu/diff/báo cáo; chưa thêm feedback tay, prompt, policy,
model call hay evaluation. Ngân sách bốn generation đã dùng hết, không tự chạy
thêm dưới danh nghĩa “tiếp tục”.

Đã cập nhật progress; raw output cũ/mới, prompt, execution policy, oracle và Git
index giữ nguyên. Không rerun/commit/push; diff check đạt.

## Chuẩn bị và nguồn đã chọn trước (lịch sử)

## Hai candidate chọn trước, giữ nguyên

Đã cố định trước khi sinh output mới: treatment/v2 BGP01 r0 và BGP02 r1. Đọc trực
tiếp record/raw/request/candidate và đối chiếu candidate với evaluation/configs.
Không chọn lại source sau khi biết output sửa.

| Ca | Source round | Candidate | Bằng chứng lỗi | Hash bundle SHA-256 |
|---|---:|---|---|---|
| dev_ebgp_prefix_01 | 0 | [runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_01-A1-0/round-0/candidate](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_01-A1-0/round-0/candidate/R1.conf) | [record](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_01-A1-0/round-0/record.json): FRR parser exit 2: no bgp ebgp-requires-ibgp/external/restart, no ebgp-multipath | `c60cd04728f00ab4008a5a95fa34ede443bd64f9e660d2871d9685280094cbf7` |
| dev_ebgp_prefix_02 | 1 | [runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/round-1/candidate](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/round-1/candidate/R1.conf) | [record](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/round-1/record.json): 6 router parser pass; daemon_load exit 13 self-neighbor trên R1/R2/R4/R5/R6 | `f4bd3b8d723e393a1747b1c2a3df1eea1271a85b261d532e4aac0e31cfdc0702` |

Bundle hash = SHA256 của UTF-8 JSON mapping filename→SHA256 từng file config,
sort_keys=true, separators comma/colon. Full sáu hash từng candidate và hash
record/request/raw nguồn tại
[selected-sources.json](../../runs/dev-one-repair-feedback-preparation-20261111-01/selected-sources.json)
và [plan.json](../../runs/dev-one-repair-feedback-preparation-20261111-01/plan.json).

BGP01 có sáu lỗi vtysh_parser; các command trong stderr có thật trong config.
BGP02 có năm lỗi daemon_load, stdout xác nhận “Can not configure the local
system as neighbor”; địa chỉ neighbor bị từ chối trong stderr trùng ip address
của chính router trong candidate. Ví dụ R1: neighbor 10.6.6.2 trùng eth2; R2:
neighbor 10.6.7.1 trùng eth3. Đây là xác minh lỗi của source, không thêm IP peer
đúng hoặc câu trả lời tham chiếu vào feedback.

## Hai feedback độc lập, đúng code hiện tại

Entry point `scripts/saved_candidate_repair.py` dùng **repair_messages hiện có**.
Initial context lấy đúng hai message system/public gốc; assistant message là
raw assistant content của source candidate, byte-exact. Với BGP02 r1, candidate
r0/feedback cũ không được giữ thêm: đây là chính sách initial + latest hiện có,
không phải tự thêm/bớt lịch sử khác giữa A1/A2. Từng cặp request giống hoàn toàn
sau khi chuẩn hóa riêng message feedback cuối.

- A1: đúng user message `FAIL`, không có tool/errors/expected/observed.
- A2: JSON do repair_messages/bounded_feedback hiện có tạo, không viết tay hoặc
  enrich. BGP01 gửi **6/6** lỗi parser với router, command/line bị từ chối và
  evidence. BGP02 gửi **5/5** lỗi daemon_load, giữ cả returncode/stdout/stderr;
  R1 có self-neighbor message và dòng neighbor 10.6.6.2 remote-as trong record.
- Đã đối chiếu sáu field device/property/expected/observed/evidence/tool với
  record nguồn: không mất observation vì giới hạn 1200 ký tự, không bớt lỗi vì
  context; evidence giữ một path/lỗi theo policy hiện có. Không có chỗ mất thông
  tin liên quan trong hai payload A2 này. Địa chỉ/ASN trong observed là nguyên
  log lỗi source; không suy hoặc bổ sung đúng peer từ oracle/reference.
- Chuẩn bị sẽ dừng nếu builder bỏ lỗi hoặc cắt observation thay vì tự viết
  feedback thay thế rồi gọi đó là A2. Tests kiểm cả hai nhánh mất dữ liệu này.

Payload thực đã đóng băng, có thể đọc trước chạy:

| Ca | Nhánh | Payload | Token input preflight | Errors sent |
|---|---|---|---:|---|
| dev_ebgp_prefix_01 | A1 | [request](../../runs/dev-one-repair-feedback-preparation-20261111-01/dev_ebgp_prefix_01-A1/request.json) | 3510 | FAIL only |
| dev_ebgp_prefix_01 | A2 | [request](../../runs/dev-one-repair-feedback-preparation-20261111-01/dev_ebgp_prefix_01-A2/request.json) | 4917 | 6 |
| dev_ebgp_prefix_02 | A1 | [request](../../runs/dev-one-repair-feedback-preparation-20261111-01/dev_ebgp_prefix_02-A1/request.json) | 3644 | FAIL only |
| dev_ebgp_prefix_02 | A2 | [request](../../runs/dev-one-repair-feedback-preparation-20261111-01/dev_ebgp_prefix_02-A2/request.json) | 5382 | 5 |

Cùng prompt v2/hash, structured public input, source candidate, model/digest,
context 8192, output 2048, sampling/seed. Payload lớn nhất 5382 input token,
reserve 2048 + margin 64 còn **698 token**. ContextGuard đo lại trước từng call;
không tăng context hoặc sửa prompt. Chỉ feedback khác nên độ dài/token input của
A2 cao hơn là một phần chi phí của loại phản hồi, không được giấu khi so sánh.

## Đúng một generation mỗi nhánh, không đổi benchmark mặc định

Dùng `trajectory(..., generation_limit=1)` để tái sử dụng output parser, token/
context guard, raw persistence và evaluator chung. Tham số tùy chọn này mặc định
None, A1/A2 benchmark vẫn tối đa sáu lần sinh và giữ stop reasons cũ. Tests xác
nhận hành vi mặc định không đổi. Lượt diagnostic có stop reason riêng
`diagnostic_generation_limit` nếu candidate fail; không tạo generation đầu mới
rồi mới repair, không có lần sinh thứ hai để sửa tiếp.

Mỗi output branch có một `generation/round-0/`: đây là chỉ số **local của lần
sinh sửa duy nhất**, không phải round 0 của source hay initial generation mới.
Engine repair_count=0 chỉ đếm repair nội bộ sau call đầu của engine; wrapper
`repair_operations=1`, `source_round` và official_benchmark=false phân biệt rõ
thao tác sửa trên candidate lịch sử. Không dùng số đó thay metric A1/A2 benchmark.

Thứ tự cố định: BGP01 A1 → BGP01 A2 → BGP02 A1 → BGP02 A2. Mỗi payload là một
request đầy đủ độc lập, không đưa output A1 vào A2 hay ngược lại. Không retry,
không resume/chọn output tốt hơn. Evaluator chỉ chấm candidate **mới**, giữ syntax
gate trước lab; không ép candidate bị gate chặn lên lab.

76 unit/contract tests đạt, gồm one-call cap cho A1/A2, default sáu call, cap
không hợp lệ bị chặn trước generation, payload chỉ khác feedback và A2 dừng
chuẩn bị khi thiếu/cắt lỗi. Chuẩn bị/pinned dependency checks không sinh model.

## Preflight và lệnh Terminal

Kiểm khóa lab/runner khác, model version/digest/quantization/license/template,
Batfish endpoint và image/binary pin đạt. Sudo yêu cầu mật khẩu. Plan khóa hash
source/candidate/prompt/input/policy/evaluator/Git index và code; có thay đổi thì
chặn trước call. Không có generation mới hoặc lab reset từ pilot này trong bước
chuẩn bị. Bằng chứng tests/dependency/root gate ở
`runs/dev-one-repair-feedback-checks-20261111-01/`.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo "$PWD/runs/batfish-venv/bin/python" "$PWD/scripts/saved_candidate_repair.py"   --plan "$PWD/runs/dev-one-repair-feedback-preparation-20261111-01/plan.json"   --out "$PWD/runs/dev-one-repair-feedback-01"
```

Output mới `runs/dev-one-repair-feedback-01/`, không ghi đè output có sẵn.
Top-level `summary.json` ghi completed/blocked, số call (tối đa 4), lỗi đầu,
restore và integrity; `results.json` ghi từng nhánh. Candidate fail là kết quả
chẩn đoán, không biến thành lỗi hạ tầng; environment/coverage error sẽ dừng chuỗi
và giữ partial results. Sau có generation, finally thử cả destroy sixrouter và
reset triangle3 static base, lưu stdout/stderr/exit; đồng thời kiểm tài nguyên
khác/network/route host giữ nguyên. Đây là evidence lifecycle, không thay chấm intent.

Mỗi branch `<case>-A1`/`<case>-A2` có prepared-request, summary và
`generation/round-0/request.json`, raw-response.json, record.json, candidate nếu
parse được, evaluation nếu đi qua output gate. Nếu JSON bị chặn, lỗi nằm trong
record; không có evaluation/result.json lúc đó là chưa tới evaluator, không phải
bằng chứng bị mất. Đọc top summary trước khi kết luận đủ bốn nhánh.


Các mô tả chưa generation/chờ sudo ở phần chuẩn bị là lịch sử; kết quả thực tế ở đầu báo cáo.
