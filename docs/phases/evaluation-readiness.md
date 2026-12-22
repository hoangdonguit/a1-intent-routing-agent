# Chuẩn bị đánh giá chính thức — 2026-11-11

**READY — cập nhật sau đồng bộ peering 2026-11-12**, chưa chạy benchmark chính thức.
Reference/fault controls24/24 đã đạt; scope eBGP hai mode đã đồng bộ theo yêu cầu
đã tồn tại và được chấm. [Bảng từng ca và chứng minh parity/evidence reuse](ebgp-peering-parity.md).
Decision/snapshot mới: `runs/evaluation-peering-parity-20261112-01/`.
Các BLOCKED, hash và lệnh kiểm chứng cũ phía dưới ghi trạng thái chuẩn bị/lịch sử,
được thay thế bởi freeze mới và mục cập nhật này; không ghi đè artifact cũ.
Lệnh `bash scripts/run_official_evaluation.sh` đã trỏ freeze READY mới nhưng chưa
thực thi. Evidence vẫn ở runs/evaluation-controls-official-01, không cần rerun:
oracle/reference/topology/ASN/fault/evaluator semantics không đổi, proof bằng hash
và diff công khai đã lưu. Giới hạn B0/ECMP, mẫu số và mọi thông số khác giữ nguyên.

## Cấu hình đề xuất chốt trước evaluation

- Topology JSON nodes/interfaces + links hiện tại, không dùng endpoint-view pilot.
  Output budget 2048, context 8192, reserve 2048 + margin 64. Dev budget pilot
  không thấy length ở cả 2048/3072; không có căn cứ tăng mặc định.
- Prompt chung **frr-system-v1** cho B1/A1/A2. v2 giúp BGP02 parser qua từ r1
  (5/6 vòng), nhưng không qua daemon load; BGP01 vẫn command sai. Topology pilot
  hai nhánh đều giữ sáu self-neighbor. Không chọn v2 từ cải thiện parser riêng.
- model_request không nhận method: initial prompt/public/schema/options giống
  nhau với B1/A1/A2 trong cùng mode/case. trajectory B1 giới hạn 1 call;
  A1/A2 initial + tối đa 5 repair, dừng pass/environment_error. A1 literal FAIL,
  A2 builder hiện tại trả violation có device/property/expected/observed/tool và
  evidence, observation tối đa 1200 ký tự, prefix lỗi vừa context. Không feedback
  tay, không solution/oracle; lịch sử initial + latest assistant + feedback.
- Temperature 0, seed 539, top_k 40, top_p 0.9, repeat_penalty 1.0, think=false,
  keep_alive 5m, không đổi sampling theo method/mode. Ba repeat cùng seed vẫn là
  ba lượt thực thi được lưu riêng, không khẳng định ba mẫu ngẫu nhiên độc lập.
- generation timeout 300 s; metadata 10 s; solver 120 s (outer B0 180 s), seed
  solver/PYTHONHASHSEED 539, unrolling 5. Convergence 60 s; syntax parser/start
  20 s/lệnh; six reset 600 s, destroy 180 s. Ping 8 s, traceroute 15 s/lệnh.
  Không coi generation timeout là upper bound toàn benchmark vì tool/reset riêng.

| Thành phần | Version/hash SHA256 |
|---|---|
| Prompt v1 | 761babde30e5a758987c5f7421d094e00abebc3aec624079b01a14d2cba781dc |
| Prompt v2 giữ làm lịch sử | f8149a79dff4fca92266bb28aaa70af8b41f1c299649621e6249e814bfaa7832 |
| Qwen qwen3:4b-instruct-2507-q4_K_M | 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0 |
| Ollama | 0.40.16, Q4_K_M, model 4.0B |
| data/benchmark/manifest.json | f9cbca3ddd2fa17eb7a2ce820e1f21b83c87f68c1907e03560112789ea14f841 |
| benchmark_evaluator.py | d60dba3bace44fe4b706653462bfdde4f4c4918918d4925a829ba41f8b958fa0 |
| verifiers.py | 42fa8e2e61e7e341a2c86f9069262f8a317e5ee77da8b1c07d50ce6029a7fe31 |
| batfish.py | 7a075b73fe63b984a2c4c665c5d2c4cd9a2ed2ad2b413a9cd7df1eccd0823977 |
| repair-policy-v2.json | 17db098edece931e98b14277d4fb4f58d638d4dc0e80c913013d66f7b30293b5 |
| experiment-v2.json | c65134d16e5574502b57cd68dd6a507a01f764cb20a01c8c96bb406b3aff5f06 |
| FRR | 10.7.1, image digest e995beaa50fdc9edb35eadcfefa29b7f062cc06f2b812613789b68fa541554d2 |
| Containerlab | 0.83.0, binary 780bf9fb99197a2f37f636777232e2a72ad386b0430dac1c26d253cbd844fd49 |
| Alpine host | 3.24.4, digest f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf |
| Batfish | test-2026.11.09.3904, digest 105a13d2f6581c7eb82cc36c413c09cdb81044f210f9155f5bf1d148aa726dbb |
| pybatfish | 2026.9.17.3748 |
| SyNET | commit 8d5c424ef4395cf6003b7a1846c03a16fd6bdc20; static adapter only |

Exact per-file hashes dataset/public/base/oracle/reference/topology/schema,
execution code/policy, model options, tokenizer/template/revision, image locks
của **cả hai lab**, tools/SyNET patches nằm trong
`runs/evaluation-readiness-20261111-01/snapshot.json`.
Aggregate hash là SHA256 của compact sorted JSON map path→SHA256:
`a6e2b3a3714adaa86645512dcbe2f40fa79fe837c627471cb74c944483b32179`.
Hash manifest dataset không thay thế hash từng file; snapshot có cả hai.
Runner manifest còn ghi full src/scripts/prompts/configs/schemas/tools/topologies/
data, seed và timeouts. `pilot_only:true` trong settings là nhãn lịch sử, không
được hiểu là runner tự giới hạn ca; split/method/case flags quyết định tập chạy.
Không đổi tên trường hay model để né metadata cũ.

## Kiểm kê dữ liệu và tính tương đương input

24 ca: evaluation_static_01..06, evaluation_ospf_01..06,
evaluation_ebgp_prefix_01..06, evaluation_path_regression_01..06.
8 dev tách riêng (2/nhóm), không trùng case ID hoặc scenario fingerprint giữa
splits theo validator. Topology triangle3 cho static/OSPF, sixrouter cho
BGP/path_regression; gateway/interface và required-path adjacency hợp lệ.
32 public specs đạt JSON Schema qua Python hệ thống/jsonschema 4.10.3; contracts
public/oracle traffic tương đương và không conflict forwarding. Batfish venv
không cài jsonschema; không cài thêm, dùng validator hệ thống cho bước này.

Actual payload được dựng không gọi model và lưu trong
`runs/evaluation-readiness-20261111-01/public-inputs/<case>/{structured,vietnamese}.json`.
Topology/base giống nhau; Vietnamese bỏ structured spec, giữ intent và fixed ASNs.
Source/destination IP/router, chiều forward, required path, regression, protocol,
mutable routing/fixed interface+gateway và OSPF area/passive/LAN tương ứng renderer
công khai trong build_benchmark.py. Đối chiếu **đủ 24** intent byte với renderer
của public spec; đây không tự chứng minh semantic parity ngoài những field đó.

**Gap trên cả sáu eBGP eval** (cũng có trong thiết kế dev): Vietnamese nói rõ
“Thiết lập eBGP trên mọi link router”; structured bgp chỉ có asns,
advertise_hosts, deny_export_hosts, required_remote_protocol, không peering-scope
field; protocol_requirements rỗng. Prompt v1 cũng không bổ sung scope này.
Chưa thể quy chênh lệch hai mode hoàn toàn cho ngôn ngữ. Cần thống nhất scope
công khai hai mode/schema và kiểm tra lại trên dev trước khi freeze mới, hoặc
phê duyệt thiết kế báo hai mode như hai nhiệm vụ khác yêu cầu, không tuyên bố
so sánh ngôn ngữ tương đương. Không dùng output Qwen eval để quyết định sửa.
Lượt này giữ nguyên mọi payload thiết kế và nêu blocker rõ.

Input initial lớn nhất 2086 token, đủ 8192/2048+64 cho cả 48 payload; context
repair phụ thuộc candidate/feedback thực, vẫn dùng guard và ghi context block
nếu không đủ. Không hứa mọi repair chắc chắn vừa từ initial count.
Chi tiết: case-audit.json, validation.json; không có LLM call để đếm token.

## Reference/fault và B0

Evidence cũ `runs/benchmark/proposal-v2-evaluation-batfish/summary.json` có
24/24 pass **Batfish only, lab not_run**; các evaluation-reference-01 và
 distinct-bgp/path-02 cũng là evidence từng scope cũ, không thay cho full hiện tại.
Chưa có bộ 24 reference result đủ syntax_checker/batfish_verifier/lab_ping_tester
và 24 seeded faults qua evaluator đã sửa cho split evaluation ở path đề xuất.
Runner yêu cầu reference pass đủ ba tool và fault summary split đúng, bao phủ
case, all_assertions_pass, coverage syntax/batfish/lab. Không tạo evidence giả.
Audit dev đã đóng bằng review thật: verdict trong
`runs/dev-env-audit-v2-03-integration-review-20261111-01/verdict.json`;
không suy evidence dev là kiểm chứng evaluation.

B0 v2-03 dev: static_01/02 và path_regression_01/02 pass; OSPF/BGP unsupported.
Offline encode xác nhận 12 eval static/path_regression thuộc adapter subset,
không chạy solver evaluation trong lượt này. Chốt trước tập chung:
**evaluation_static_01..06 + evaluation_path_regression_01..06**, 12 ca ×3 =36
trial/method, structured only. Danh sách chính xác trong case-audit.json.
OSPF/eBGP giữ unsupported, không thay bằng solver template/reference tự viết;
B0 không có Vietnamese parser. Full B0 coverage 12/24 ca, 36/72 trial thuộc
subset; trạng thái thật của 36 trial đó vẫn phải đo. Không loại ca theo kết quả
solver sau chạy. Các repeat B0 là lặp timing/execution, không ca độc lập mới.

## Quy tắc phân loại và mẫu số định trước

- Invalid JSON/length/parse, FRR command/load không hợp lệ theo lab, scope sai,
  property intent vi phạm có bằng chứng: candidate fail; không retry format.
- Thiếu dependency/capture/API/context, lifecycle hỏng, tool disagreement:
  environment_error theo evaluator; giữ first action và report property. Không
  đưa lỗi hạ tầng vào feedback để model sửa, không đổi thành candidate fail.
- Unsupported B0 báo coverage riêng. ECMP/all_paths: lab chỉ chấm khi FIB single
  path và evidence đủ; phát hiện multipath hoặc thiếu proof exhaustive thì giữ
  unsupported/coverage environment_error như code, không coi là pass hay vi phạm
  intent đã chứng minh. Báo observed violations riêng nếu đồng thời tồn tại.
- Tỉ lệ toàn bộ **verified pass / planned trials** là tỷ lệ xác minh, kèm riêng
  candidate fail, env, unsupported, missing. Không gọi env là fail model.
  Báo thêm pass/(pass+candidate fail) và mẫu số scoreable; không lặng lẽ bỏ env.
  B0 so sánh chỉ trên tập chung định trước; công bố planned36 và paired-scoreable
  thực tế. Không dùng full216 Qwen vs36 B0 làm so sánh trực tiếp.
- Không retry generation. Hạ tầng rerun phải được chỉ định trước khi xem output
  thay thế: new run directory, parent run/trial/reason, giữ cả hai; báo primary
  original và sensitivity rerun riêng, không best-of. Coverage unsupported không
  tự retry như sự cố ngẫu nhiên. Khi tool/data thay đổi, freeze lại và evidence
  mới; không resume manifest cũ.

## Lệnh kiểm chứng riêng, không gọi model

Đã bổ sung entry point chỉ điều phối CLI hiện có, lưu manifest/hash/log/summary
và luôn thử six destroy + triangle reset cuối. Nếu reference fail thì không chạy
fault; giữ lỗi để sửa đúng công cụ/dữ liệu, không tối ưu prompt từ eval.
Sudo đã xác minh yêu cầu mật khẩu. Chạy riêng:

```bash
set -euo pipefail
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent/runs/batfish-venv/bin/python \
  scripts/evaluation_controls.py --out runs/evaluation-controls-official-01
```

Output mới không overwrite/resume. Đọc summary.json, commands.json,
references.log, references/<case>/result.json, faults.log,
faults/summary.json và faults/<case>/evaluation/, restore-six.log,
restore-triangle.log. Inner lifecycle evidence được dẫn từ logs. Nếu wrapper
thất bại, đọc log của step đầu tiên exit khác0 và result case đầu tiên non-pass.
Ngay cả controls completed vẫn chưa giải quyết blocker parity.

## Lệnh chính thức đã chuẩn bị, CHƯA THỰC THI

`bash scripts/run_official_evaluation.sh` bị gate decision BLOCKED và kiểm
snapshot hash trước sudo/model. Chỉ mở READY sau review evidence thật và xử lý
parity; nếu phải sửa input thì cần snapshot/evidence/manifest mới, giữ bản này.
Script gọi đúng CLI dưới đây tuần tự:

```bash
sudo /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent/runs/batfish-venv/bin/python \
  scripts/run_benchmark.py --split evaluation --method B0 B1 A1 A2 \
  --input-mode structured --repeat 3 --prompt-version frr-system-v1 --output-budget 2048 \
  --reference-evidence runs/evaluation-controls-official-01/references \
  --fault-evidence runs/evaluation-controls-official-01/faults/summary.json \
  --out runs/evaluation-official-structured-01
sudo /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent/runs/batfish-venv/bin/python \
  scripts/run_benchmark.py --split evaluation --method B1 A1 A2 \
  --input-mode vietnamese --repeat 3 --prompt-version frr-system-v1 --output-budget 2048 \
  --reference-evidence runs/evaluation-controls-official-01/references \
  --fault-evidence runs/evaluation-controls-official-01/faults/summary.json \
  --out runs/evaluation-official-vietnamese-01
```

Thứ tự manifest: nhóm static, OSPF, BGP, path_regression; từng nhóm case01..06,
case→repeat0..2→method theo CLI. Structured 288 trial (216 Qwen +72 B0),
Vietnamese216 Qwen; tổng504 trial, Qwen432 trajectory, tối đa1872 generations
(936/mode =72×1 +144×6). B0 72 entries gồm36 unsupported dự kiến.
Không song song hai topology/mode/runner; cùng reference/fault evidence.

Default benchmark không fail-fast toàn bộ khi một trajectory environment_error;
trajectory đó dừng, runner có thể tiếp ca. Wrapper kiểm đủ count, trạng thái và
restore giữa hai mode, không tiếp mode khi env/restore lỗi. Exit1 do candidate
fail và exit2 do B0 unsupported dự kiến không tự kết luận runner hỏng: đọc JSON.
restore.json chứa restored evidence path, cần summary ở path đó pass;
không dùng mỗi exit code để suy intent hoặc restore.

Resume chỉ CLI --resume với manifest **bằng toàn bộ**, không đổi settings/code/
data/evidence path; skip trial có summary.json (kể cả fail/env), không lặp trial
hoàn tất. Trial dở không summary bị từ chối, giữ và dùng run mới có liên kết.
Không resume các pilot cũ hoặc tự điền trajectory chưa sinh. Manifest-only đã
thực thi ở structured-final-manifest và vietnamese-final-manifest dưới readiness
run, không phải benchmark đã chạy hoặc READY. Output chính thức chưa được tạo.

Ước lượng: extrapolate v2-03 ×9 từ24→216 Qwen trial/mode cho structured15,93 h,
Vietnamese8,83 h, tổng24,76 h; lịch sử có dừng sớm/env nên đây là kịch bản lạc
quan. Dev v1 BGP dùng đủ6 calls mất1065–1136 s/trajectory: nếu cả144 agent/mode
hết budget tương tự thì riêng agent42,6–45,5 h/mode; cộng72 B1/mode khoảng3,6–3,8 h,
tức92–99 h hai mode, chưa tính B0/restores và các ca tool/lab tốn hơn. Không hứa
thời gian cố định; worst-case generation timeout đơn lẻ 1872×300=156 h chưa tool.
Giữ đủ5 repair, không rút ngân sách để khớp ước lượng.

## Bảng và tổng hợp đã chuẩn bị

`trial-report-template.csv` dưới readiness run có504 dòng trống đúng planned
trial (không giả metric=0). Điền bằng summary và record/raw từng round, gồm:
mode/case/group/method/repeat/status/calls/repair_count/length/parser-pass-rounds/
full-syntax-pass-rounds/first-syntax-round/first-error/final-error/Batfish/lab/
coverage/input-output-token/LLM-tool-trial-time/artifact.

Full syntax pass là toàn syntax_checker report pass, không chỉ vtysh parser.
Báo tỷ lệ vòng syntax pass/calls và trajectory từng vượt syntax/planned;
output parse fail không được tính syntax pass; chưa tới stage ghi NR. First error
lấy round đầu có violation hoặc env, không thay bằng lỗi cuối; ghi tool/property/
device/evidence. Tổng token/thời gian cộng tất cả vòng, không chỉ candidate cuối;
missing metric null, B0 tokens N/A. Milestones1/3/5 là repair index trong cùng
trajectory, dừng pass trước đó carried-forward; không coi thành mẫu mới.

Bảng tổng hợp mỗi mode×method×group: planned/attempted/pass/fail/env/unsupported/
missing; syntax-stage reach rate/full-case pass rate; repair distribution, token,
time, coverage. Giữ hai mode tách nhau; không kết luận ngôn ngữ khi parity chưa
được xử lý. So sánh ghép cặp theo case/repeat bằng CLI hiện có:

```bash
runs/batfish-venv/bin/python scripts/analyze.py runs/evaluation-official-structured-01/results.json --left A1 --right B1
runs/batfish-venv/bin/python scripts/analyze.py runs/evaluation-official-structured-01/results.json --left A2 --right B1
runs/batfish-venv/bin/python scripts/analyze.py runs/evaluation-official-structured-01/results.json --left A2 --right A1
```

Vietnamese thay path rồi chạy cùng ba comparison. B0: trước khi gọi analyze,
filter results structured theo b0_common_cases trong case-audit.json, lưu rows
mới, không sửa results; chạy --left B1/A1/A2 --right B0. Không chọn case dựa vào
pass. Bootstrap10.000, seed539, cluster case trong task_group, giữ repeats/method
cùng case; công bố paired_cases/paired_trials và cặp không scoreable, better/
equal/worse. Không coi216 trial hay936 vòng là số bài toán độc lập.

## Kiểm tra đã làm và bước còn thiếu

- 80 unit/contract tests pass, gồm controls failure→skip faults→restore cả hai.
- CLI controls --help, official shell bash -n, benchmark hai manifest-only đạt.
- Model metadata/template/version, Docker pin IDs/binary và Batfish endpoint hiện
  tại đạt; SyNET checkout commit và image kiểm đọc, không chạy solver/model.
- Offline schema/contracts/data split +48 initial contexts đạt; parity gap đã nêu.
- Còn thiếu live evaluation reference/fault controls và quyết định parity trước
  READY. Benchmark không bị chặn chỉ bởi model fail thấp hoặc B0 coverage hẹp.
- Chưa chạy Qwen evaluation/lab controls mới, chưa commit/push. Giữ nguyên index,
  artifact/prompt/oracle/model/execution policy; chỉ thêm preparation scripts/test
  và tài liệu, không đổi hành vi evaluator/benchmark. git diff --check đạt.


## Kết quả reference/fault thật — 2026-11-12

Run `runs/evaluation-controls-official-01/`: completed, first_error=null.
Reference và fault subprocess đều exit0. Đọc trực tiếp đủ48 result.json,
đối chiếu report/check/evidence file và fault target theo property/device;
không chỉ tin summary hoặc exit code.

| Nhóm ca evaluation | Reference kỳ vọng / thật | Lỗi gieo kỳ vọng / thật | Thuộc tính lỗi |
|---|---|---|---|
| static_01..06 | 6 pass / 6 pass | 6 bị bắt / 6 bị bắt | traffic:0:reachability |
| ospf_01..06 | 6 pass / 6 pass | 6 bị bắt / 6 bị bắt | ospf_interface theo router/interface mục tiêu |
| ebgp_prefix_01..06 | 6 pass / 6 pass | 6 bị bắt / 6 bị bắt | prefix LAN bị thiếu announcement hoặc lọt export filter |
| path_regression_01..06 | 6 pass / 6 pass | 6 bị bắt / 6 bị bắt | traffic:2:reachability (kết nối nền) |

Tất cả24 reference có syntax_checker, lab_ping_tester, batfish_verifier pass.
Tất cả24 fault candidate là fail với đúng target, không environment_error;
đủ ba tool reports. Coverage fault là **một lỗi định trước mỗi ca**, không phải
mọi loại lỗi đều đã được gieo. Report từng tool có thể phát hiện thuộc tính khác
nhau; không tuyên bố cả ba tool đều độc lập bắt cùng target. BGP prefix được
lab và Batfish xác nhận; OSPF interface target được Batfish xác nhận. Các lỗi
static/path có Batfish reachability và bằng chứng lab trong cùng full evaluator;
review lưu đầy đủ findings/detected_by cho từng ca.

Evidence:
- Reference: `runs/evaluation-controls-official-01/references/<case>/result.json`
  và syntax/lab/batfish/lifecycle bên cạnh; references/summary.json, references.log.
- Fault: `runs/evaluation-controls-official-01/faults/<case>/result.json` và
  evaluation/, candidate/; faults/summary.json chứa target/assertion từng ca.
- Review đủ24 dòng case, target/device/property, tool phát hiện và đường dẫn:
  `runs/evaluation-controls-review-20261112-01/review.json`.

Hai outer restore step đều exit0, deep lifecycle summary pass:
- `runs/sixrouter/evidence/20261112T000452-039096+0700-six-destroy/summary.json`.
- `runs/triangle3/evidence/20261112T000452-440185+0700-reset/summary.json`.

Wrapper log ở restore-six.log, restore-triangle.log trong controls run. Đây là
bằng chứng lifecycle khôi phục trong scope container/interface/FRR/direct-link;
intent được xác nhận bởi reference evaluator reports riêng, không bởi restore.
Không có thao tác lỗi đầu tiên trong controls; mọi step hoàn tất.

Đối chiếu độc lập sau run: protected/code hiện tại bằng controls manifest,
snapshot readiness khớp mọi file; Git index hash không đổi. Không sửa snapshot,
controls output hoặc manifest lịch sử. Không gọi Qwen, rerun lab/controls hoặc
benchmark chính thức khi review; chỉ sửa tài liệu và lưu review dẫn xuất.

Trạng thái còn lại: **BLOCKED do parity eBGP**, không do evaluator/reference/fault.
Cần thống nhất yêu cầu công khai của hai mode (và schema nếu cần), kiểm tra trên
dev rồi freeze mới; hoặc quyết định rõ hai mode là hai nhiệm vụ khác yêu cầu,
không dùng như phép so sánh ngôn ngữ tương đương. Chưa có quyết định đó nên giữ
gate cũ đóng, chưa thực thi run_official_evaluation.sh. B0/ECMP coverage và
sampling/seed/repeats/mẫu số vẫn theo kế hoạch, không thay theo kết quả controls.
Lượt này không đổi code; không cần chạy lại tests80 đã đạt cho thay đổi tài liệu.
git diff --check đạt.


## Trạng thái sau structured chính thức — 2026-11-12

Freeze parity READY giữ nguyên. Audit continuation-02 xác nhận đủ288/288 trial,
manifest/source/index khớp freeze và restore cuối pass. Tuy nhiên primary có85
environment_error, gồm76 Batfish connection refused; dịch vụ hiện exited143.
Vietnamese continuation-01 đúng manifest nhưng0/216 summary. **Chuyển mode
BLOCKED theo quy tắc env đã chốt**, không retry/đổi nhãn hoặc bypass launcher.
Xem [báo cáo structured](official-structured-evaluation-20261112.md) để có inventory
từng lỗi, số đếm/mẫu số, paired CI và bước xác minh hạ tầng tối thiểu. Các mục
“chưa thực thi” phía trên mô tả thời điểm readiness trước benchmark.


## Review live replay — 2026-11-13

Root real-query readiness và8/8 full replay assertions tại
`runs/evaluation-evaluator-replay-live-20261112-01/` đã được xác minh; hai deep
restore pass,primary/index/code giữ nguyên. Đóng điều kiện thiếu sudo/root/
small lab replay. Vietnamese vẫn BLOCKED vì coverage/disagreement và phase
policy/operational freeze chưa chốt; không đổi frozen decision cũ hoặc bỏ85
primaryenv. [Báo cáo cập nhật](official-evaluator-audit-20261112.md).
