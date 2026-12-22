# Pilot topology endpoint view — kết quả 2026-11-11

Trạng thái: đã hoàn tất đúng hai generation; cả hai candidate fail tại daemon load.
Đây là diagnostic một vòng sửa BGP02/A2, hai nhánh, tối đa hai generation,
không phải benchmark chính thức. Không resume hoặc thay thế kết quả cũ.

## Bằng chứng input trước

Đọc actual payload
`runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A2/generation/round-0/request.json`:
message 2 chứa public structured input, message 3 nguyên raw source candidate,
message 4 A2 do builder hiện có tạo. Topology có 9 node, 10 link; IP đủ ở cả
hai đầu, gắn rõ node/interface trong `nodes[].interfaces[]`. `links[].a/b`
chỉ chứa node/interface, không kèm IP. Vì vậy tìm remote IP cần nối links với
interface inventory. Không có bằng chứng mất IP, cũng không suy nguyên nhân
model sai chỉ từ output. Biểu diễn hiện tại chưa phải bảng local/remote IP theo
router; pilot kiểm tra cách trình bày cùng dữ kiện, không bổ sung tri thức.

Nguồn cố định: treatment syntax pilot BGP02/A1 r1,
`runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/round-1/candidate/`.
Bundle SHA256 `f4bd3b8d723e393a1747b1c2a3df1eea1271a85b261d532e4aac0e31cfdc0702`
(canonical JSON map tên file → SHA256, sort_keys, separators compact).
Per-file/source record/raw hashes được kiểm tra lại trong
`runs/dev-topology-view-plan-20261111-01/plan.json`.

| Router | Self-neighbor nguồn và sau A2 trước | Neighbor remote-as bị xóa trong A2 trước |
|---|---|---|
| R1 | 10.6.6.2 | 10.6.6.1; 10.6.7.2 |
| R2 | 10.6.7.1 | 10.6.7.2 |
| R3 | Không | Không |
| R4 | 10.6.3.2 | Không |
| R5 | 10.6.4.2; 10.6.7.2 | Không |
| R6 | 10.6.5.2 | Không |

Cả sáu self-neighbor là IP local trên chính router đó; record daemon xác nhận
lỗi trên R1/R2/R4/R5/R6. R1→10.6.6.1 là đầu R6 eth2 đối diện R1 eth2;
R2→10.6.7.2 là đầu R5 eth3 đối diện R2 eth3. R1→10.6.7.2 không là đầu link
trực tiếp của R1. Có ba dòng bị xóa, trong đó hai dòng trỏ tới đầu link trực tiếp.
Đây là đối chiếu vật lý, chưa phải kết luận mỗi link phải có phiên BGP.
Public spec yêu cầu reachability H1↔H3, protocol BGP, ASN từng router, advertise
H1/H2/H3 và deny export H2; không liệt kê explicit từng peer bắt buộc trong
protocol_requirements. Lần trước syntax chặn trước intent: chưa có bằng chứng
checker cho các peer bắt buộc hay reachability; không tính xóa dòng là sửa đúng.

Audit dẫn xuất, gồm topology/spec nguyên input và diff neighbor:
`runs/dev-topology-view-preparation-20261111-01/source-input-audit.json`.

## Thiết kế đóng băng

- Control byte-identical actual A2 payload trước. Treatment chỉ đổi trường
  topology của public message: giữ nguyên nodes/metadata, thay links bằng
  physical_links_by_router, mỗi dòng local_interface/local_ipv4/remote_node/
  remote_interface/remote_ipv4. Bao phủ cả 10 link, 17 dòng theo router kể cả
  host; kiểm tra tái dựng tập cạnh bằng đúng tập cạnh nguồn.
- Formatter chỉ nhận dict topology, không I/O, không đọc oracle/reference,
  không xem spec/desired routes, không chọn BGP link hoặc sinh neighbor command.
- System v2, candidate, A2 feedback đủ 5 errors, base configs/spec, options,
  model/digest, seed và execution policy giữ nguyên. Feedback không cắt/bỏ lỗi.
- A2, đúng một call/nhánh, control rồi treatment; context 8192, cap 2048,
  margin 64. Tokenizer pinned: control 5382 token (dư 698), treatment 6031
  (dư 49). Không tăng context. Runtime vẫn kiểm tra context thực/model loaded.
- Prompt v2 SHA256 f8149a79dff4fca92266bb28aaa70af8b41f1c299649621e6249e814bfaa7832.
  Model/options/prompt catalog đầy đủ trong plan; actual request phải bằng plan.
- Dùng chung trajectory/evaluator hiện có, chặn syntax trước lab. Kết thúc thử
  cả six-destroy và triangle-reset, giữ evidence riêng; đây là lifecycle evidence,
  không chứng minh intent pass. Environment error dừng pilot, không retry.

Entry point: `scripts/topology_repair_pilot.py --plan ... --out ...`;
chế độ --prepare-only chỉ dựng/tokenize payload, không gọi model.
Runner một vòng cũ chỉ được tổng quát số nhánh theo plan và thêm nhãn branch;
CLI diagnostic cũ vẫn bốn call; benchmark default không đổi.

Preflight: lock/process check không thấy runner khác; Docker có triangle3 và
Batfish, không có sixrouter; pinned lab images/containerlab và Batfish endpoint
đạt; Ollama model metadata đạt. Log trong
`runs/dev-topology-view-preparation-20261111-01/` (dependencies.json,
model-preflight.json, containers.txt, processes.txt, tests.log).
79 unit/contract tests đạt, chưa phải live integration của pilot mới.
Git index hash khớp trước pilot feedback; protected snapshot bao gồm raw pilot đó.

## Chạy và đọc kết quả

Output mới duy nhất: `runs/dev-topology-view-repair-01/`, không overwrite/resume.
Đọc summary.json, results.json, từng control/treatment/generation/round-0/
request.json, raw-response.json, record.json, candidate/ và evaluation/, cùng
restore/*/*command.json. summary có restore và integrity, không có restore.json
riêng. Giữ nguyên cả lỗi nếu bị chặn.

Kết quả thực được bổ sung dưới đây. Chuẩn bị/preflight phía trên là lịch sử
trước khi chạy; không phải bằng chứng kết quả intent.
Một lần sửa mỗi nhánh chỉ cung cấp tín hiệu thăm dò, không chứng minh nguyên nhân
hoặc hiệu quả tổng quát của biểu diễn topology.


## Kết quả thực tế

`runs/dev-topology-view-repair-01/summary.json`: completed, first_error=null,
đúng hai call, mỗi nhánh một repair. Cả hai fail / diagnostic_generation_limit,
không environment_error. Raw done=true/reason=stop, không output length;
JSON parse đủ sáu configs, config khớp raw và evaluator frozen configs.
Review dẫn xuất riêng: `runs/dev-topology-view-review-20261111-01/comparison.json`
và diff từng file, không ghi đè artifact gốc.

| BGP02/A2 | Self-neighbor trước→sau | Parser router pass | Daemon router pass | Peer/Batfish/lab intent | Cuối | Input/output token | LLM/tool/tổng (s) |
|---|---|---|---|---|---|---|---|
| Control | 6→6 | 6/6 | 1/6 | Chưa chấm | fail | 5382/1620 | 206.09 / 6.87 / 213.29 |
| Treatment | 6→6 | 6/6 | 1/6 | Chưa chấm | fail | 6031/1552 | 226.87 / 6.78 / 234.06 |

Tổng engine không gồm setup/model metadata và restore cuối. Treatment tăng
649 input token (+12,1%), giảm 68 output token; tổng engine tăng 20,77 s (+9,7%)
trong lượt này. Thứ tự control→treatment và một sample không đủ kết luận latency
hay hiệu quả tổng quát. Runtime context thực 8192, tokenizer/API input khớp,
không crop input/feedback hoặc tăng context; treatment còn 49 token sau margin.

| Router | Self-neighbor còn ở cả hai nhánh | Parser control/treatment | Load control/treatment |
|---|---|---|---|
| R1 | 10.6.6.2 | pass/pass | fail/fail |
| R2 | 10.6.7.1 | pass/pass | fail/fail |
| R3 | Không | pass/pass | pass/pass |
| R4 | 10.6.3.2 | pass/pass | fail/fail |
| R5 | 10.6.4.2; 10.6.7.2 | pass/pass | fail/fail |
| R6 | 10.6.5.2 | pass/pass | fail/fail |

Thao tác đầu tiên thất bại của mỗi nhánh: isolated daemon load R1, exit 13,
stdout “Can not configure the local system as neighbor”, stderr xác định
neighbor 10.6.6.2 remote-as 65006. Sau đó các router khác vẫn được checker kiểm
tra và lưu evidence; tất cả năm router lỗi đều cùng loại self-neighbor đã có
trong nguồn. Không có lỗi parser mới. Không áp candidate lên lab kết nối thật
vì syntax gate chưa đạt. Đây là bằng chứng FRR isolated load trên image pin,
không phải bằng chứng hội tụ BGP hoặc reachability.

### Diff neighbor so với source

Không nhánh nào thêm dòng neighbor. Các dòng dưới đây là remote-as bị xóa;
IP/ASN này chỉ xuất hiện trong báo cáo đối chiếu artifact, không thêm vào prompt.

| Nhánh | Router | Neighbor bị xóa (remote-as) |
|---|---|---|
| Control | R1 | 10.6.6.1 (65006); 10.6.7.2 (65005) |
| Control | R2 | 10.6.7.2 (65005) |
| Treatment | R1 | 10.6.7.1 (65005); 10.6.7.2 (65005) |
| Treatment | R2 | 10.6.5.2 (65006) |
| Treatment | R4 | 10.6.7.1 (65005) |
| Treatment | R6 | 10.6.7.2 (65005) |

Control đổi R1/R2, candidate giống byte với A2 BGP02 của pilot feedback trước.
Treatment đổi R1/R2/R4/R6 và giữ hai neighbor direct-link mà control xóa
(R1→10.6.6.1, R2→10.6.7.2). Năm neighbor treatment xóa đều không trỏ tới
đầu link trực tiếp của chính router đó. Điều này cho thấy output khác theo cách
trình bày, nhưng không xác nhận sửa intent đúng: cả sáu self-neighbor còn nguyên,
required-peer checker chưa tới, cũng chưa biết các dòng khác còn lại có đủ/đúng.
Không chấm xóa dòng là thành công.

### Tính toàn vẹn và đường dẫn

Actual request khớp prepared plan cả hai nhánh; sau chuẩn hóa topology thì mọi
field/message/options bằng nhau. Non-topology public fields cũng bằng nhau;
feedback A2 nguyên đủ năm errors, raw assistant nguồn và prompt v2 giữ nguyên.
Metadata Ollama version/tags/show giống nhau, đúng digest đã pin; prompt hash,
source record/raw/config hashes và protected/code hashes khớp plan. Index và
artifact lịch sử giữ nguyên, other_resources_unchanged=true.

Mỗi nhánh dưới `runs/dev-topology-view-repair-01/{control,treatment}/`:
- Payload: `generation/round-0/request.json`.
- Response: `generation/round-0/raw-response.json`; candidate: cùng vòng `candidate/`.
- Record/evaluator: `generation/round-0/record.json`, `evaluation/result.json`.
- Parser/load từng router: `evaluation/syntax/syntax-result.json`; load commands
  R1/R2/R3/R4/R5/R6 lần lượt 0016/0033/0047/0064/0081/0098-command.json.
- Model metadata: `model-preflight/model-preflight.json`.

Restore hai bước exit 0; log wrapper trong run mới:
`restore/six-destroy/0001-command.json`, `restore/triangle-reset/0001-command.json`.
Log lifecycle sâu xác nhận sixrouter destroy pass tại
`runs/sixrouter/evidence/20261111T225834-247965+0700-six-destroy/summary.json`;
triangle reset pass tại
`runs/triangle3/evidence/20261111T225834-617805+0700-reset/summary.json`.
Direct-link smoke 12/12 probes pass, source files unchanged; scope ghi rõ
container/interface/FRR/direct-link, no intent/oracle verification. Đây là bằng
chứng restore về baseline trong phạm vi lifecycle, không chứng minh candidate pass.

### Nhận định và giới hạn

Chưa nên chọn representation mới làm mặc định: không giảm self-neighbor hoặc
đưa candidate qua syntax gate, input dài hơn và headroom chỉ 49 token. Giữ
formatter/artifact làm đối chứng nghiên cứu; pilot chỉ một candidate, một lần
sửa mỗi nhánh, không loại trừ lợi ích trên nguồn khác. Giả thuyết “IP đầu xa bị
thiếu trong payload” bị bằng chứng input bác bỏ; giả thuyết mapping khó vì trình
bày chưa cho cải thiện ở lỗi mục tiêu. Cần điều tra khả năng model áp dụng lỗi
được chỉ ra/độ neo vào candidate trước khi chọn thí nghiệm tiếp; chưa tự sửa
prompt, thêm feedback tay hoặc chạy thêm model/lab. Các peer bắt buộc,
reachability/prefix-policy vẫn chưa được kiểm chứng trên hai candidate này.

Chỉ cập nhật tài liệu và review dẫn xuất trong lượt đọc kết quả; không thay code,
không rerun/model call/evaluation split/commit/push. 79 tests offline đã đạt trước
run; không chạy lại tests khi chỉ sửa báo cáo. git diff --check đạt.
