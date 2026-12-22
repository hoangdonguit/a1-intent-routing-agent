# Rà soát cuối bộ chấm và kế hoạch phục hồi — 2026-11-13

**Vietnamese BLOCKED.** Đã rà đủ9 lượt và63 cặp property, chưa tìm thấy lỗi
Python làm mất output. Các lỗi còn lại là grammar coverage và bất đồng giữa
mô hình Batfish với lab chưa hội tụ. Không đổi grader, oracle, prompt/model,
dataset hoặc quy tắc pass/fail. Giữ nguyên288 structured primary results.

Live guard smoke startup/resume/API outage qua main runner đã được chạy và
xác minh đạt cả hai scenario;182/182 lệnh restore exit0, Batfish phục hồi.
Các mục chuẩn bị/chờ sudo bên dưới là lịch sử trước run này. Chưa regrade các nhóm76 lượt hoặc chạy lại
agent; mọi lệnh dưới đây là chuẩn bị, không là kết quả benchmark mới.

## Chín lượt còn mở: kết quả và bằng chứng

Nguồn bảng từng lượt:
[nine-errors.json](../../results/evaluator-resolution-20261113/nine-errors.json).
Mỗi row có case/method/repeat/vòng, hash candidate, source record, tool status,
property và đường dẫn evidence. Ký hiệu P=pass,F=fail,E=environment_error.

| Case | Method | Repeat | Repair index | Syntax | Lab | Batfish | Thuộc tính chưa chấm đồng nhất |
|---|---|---:|---:|---|---|---|---|
| evaluation_static_05 |A2|0|2|P|F|E|initIssues/parse_warnings: R3 static next-hop /32|
| evaluation_static_05 |A2|1|2|P|F|E|như trên|
| evaluation_static_05 |A2|2|2|P|F|E|như trên|
| evaluation_ebgp_prefix_01 |A2|0|1|P|F|E|initIssues/parse_warnings: no bgp deterministic-med trên6router|
| evaluation_ebgp_prefix_01 |A2|1|1|P|F|E|như trên|
| evaluation_ebgp_prefix_01 |A2|2|1|P|F|E|như trên|
| evaluation_ebgp_prefix_03 |A2|0|1|P|F|P|15prefix presence +6directed reachability|
| evaluation_ebgp_prefix_03 |A2|1|1|P|F|P|như trên; R5 còn neighbor remote-as6002|
| evaluation_ebgp_prefix_03 |A2|2|1|P|F|P|như repeat0|

Các record đều resolve về `runs/evaluation-official-structured-03/`:
`<case>-A2-<repeat>/round-<repair_index>/record.json` và `evaluation/` bên cạnh.
Không thay nhãn primary vì lab có violation đồng thời.

### Parser/coverage: không có chứng cứ output bị Python làm mất

- Dựng lại snapshot bằng code hiện tại cho đủ9 source candidate: toàn bộ file
  snapshot byte-equal snapshot gốc, bao gồm hosts/layer1/configs/normalization
  metadata. Snapshot chỉ có lexical normalization đã khóa `exit`/`no shutdown`;
  không xóa static route hoặc `no bgp deterministic-med`.
- Static05: Batfish snapshot R3 line21 còn nguyên
  `ip route 192.168.3.0/24 192.168.3.10/32 1`; FRR dry parser và daemon load
  pass; pinned Batfish ghi unrecognized syntax trong initIssues/parseWarning.
  Chưa thể chứng minh semantics của token /32 giống next-hop IPv4 trần, nên
  không tự bỏ `/32`. Coverage liên quan static RIB/path/forwarding; không suy
  candidate fail chỉ từ warning, cũng không bỏ warning vì prefix có vẻ cục bộ.
- eBGP01: đúng dòng `no bgp deterministic-med` còn trong snapshot và warning
  tại6router. MED ordering có thể ảnh hưởng chọn đường BGP; không tự xóa dòng
  rồi khẳng định equivalent. Đây là grammar coverage của pinned Batfish, không
  là JSON/schema correctness hay Python dataframe extraction failure.
- Regression fixture lấy từ output thật,19,5KB tại
  `tests/fixtures/evaluator-errors-20261112.json`, có source path/hash. Tests so
  snapshot byte-equal, đối chiếu warning đúng line (Text của Batfish trim indent),
  giữ nguyên peerState/ASN/state và kiểm rằng prefix absent trong raw RIB vẫn
  absent sau parse. Không đưa fixture/oracle vào model payload.

Không có bản sửa grader để phải chạy lại một chiến dịch lab trước/sau. Bằng
chứng syntax+lab gốc, Batfish-only diagnostic mới và full live replay vừa có
được dùng đúng phạm vi; không gọi unit test là lab validation.

### Bất đồng: cùng prefix/chiều, khác trạng thái và semantics mô hình

63 cặp property (21×3 repeat) được đối chiếu ở
[property-alignment.json](../../results/evaluator-resolution-20261113/property-alignment.json):

- 15prefix/repeat: cùng node,IPv4 prefix,presence=true,protocol=bgp. Lab raw
  `show ip route json` thực sự có entries=[] cho các prefix đang xét; không
  mất BGP route khi Python parse. Row Batfish routes của chính node/prefix bằng
  observed lưu trong check, có protocol=bgp. Không nhầm IPv4 với AF/VRF khác.
- 6flow/repeat: đúng H1↔H2,H1↔H3,H2↔H3, cùng source/destination IPv4 và nguồn
  interface. Đối chiếu `Flow` trong reachability JSON với argv ping `-I eth0`,
  host container và oracle check index. Lab dùng receiver capture cho **chiều
  forward**; round-trip ping chỉ diagnostic, không dùng để đảo kết quả chiều đi.
- Public policy của case03 không có deny_export_hosts. Cấu hình gốc đã được
  wrapper giữ nguyên, không có candidate/reference bị tráo. Peering policy và
  fixed ASNs cùng input; repeat1 khác ở R5 remote-as6002 so với65002 của
  repeat0/2, không bị parser sửa hoặc bỏ mất.
- **Không cùng trạng thái hội tụ:** lab convergence.timeout=true,
  protocol_ready=false; có peer Policy/Active/Idle và thiếu remote prefixes.
  Batfish tính routes/reachability ở trạng thái mô hình đã hội tụ trong Cumulus
  wrapper, không quan sát runtime timers hoặc peerState Policy của FRR lab.
  Stable kernel FIB không chứng minh protocol convergence. Vì vậy không thể
  dùng một lần đợi thêm/ping hoặc chọn một tool để kết luận chung.

Giới hạn còn mở: profile/default eBGP import-export policy của FRR so với mô hình
Cumulus, cộng các peer sai/thừa. Evidence cho thấy policy block và peering lỗi
ở lab; chưa có controlled dev isolation để quy toàn bộ chênh lệch cho một dòng
config/default. Trạng thái cuối vẫn **chưa kết luận bằng cả hai tool**, giữ env.

### Nếu nhóm muốn đổi grading: delta và phạm vi phải chốt

Chưa áp dụng bất kỳ lựa chọn nào:

1. Canonicalize static `/32` hoặc bỏ qua `no bgp deterministic-med`/warning sẽ
   thay input semantics hoặc parse-completeness gate. Ba static05 A2 round2 và
   ba eBGP01 A2 round1 bị ảnh hưởng trực tiếp; candidate eBGP04 A2 repeat2 round2
   đã lộ cùng parser gap trong sensitivity cũng phải xét. Không bảo đảm nhãn
   mới là fail hay pass nếu chưa full verify. Scan primary outputs thấy token
   `/32` next-hop ở3round và deterministic-med ở29round (25 trong số đó đã
   fail trước/ở syntax, không được nhảy qua gate). Danh sách exact tại
   [impact inventory](../../results/evaluator-resolution-20261113/potential-grading-change-impact.json).
2. Bổ sung profile/native-FRR semantics cho Batfish là thay khả năng mô hình hóa,
   cần controls dev và reference/fault liên quan, freeze/version mới. Phạm vi
   rà tối thiểu là toàn54 Qwen trajectory eBGP của6case×3method×3repeat;3
   disagreement đã biết nằm trong đó. Không đổi oracle hoặc để lab/Batfish lấn
   át nhau. Trước/sau phải tách, không viết đè primary.
3. Quy tắc quyết định fail ưu tiên hơn disagreement/coverage sẽ thay combiner
   đã khóa; **không thực hiện**. Violation của một tool vẫn giữ evidence nhưng
   không biến phần công cụ chưa chấm được thành model fail.

## Kiểm chứng và live startup/resume guard

[Live replay đã xác minh](../../results/official-evaluator-audit-20261112/live-replay-review.json)
vẫn hợp lệ:2reference pass,2fault fail đúng target ở lab/Batfish,4saved candidate
round có1pass/2fail/1parser env; root endpoint/version/query thật và2deep restore
pass. Grader/data không đổi trong lượt này. Đây không giải quyết hai grammar
gap hoặc trạng thái hội tụ của case03.

91 unit/contract tests đạt, bao gồm regression output thật và **resume** skip
completed env summary → probe trước pending trial → API failure chặn tạo trial.
Code guard hiện có không sửa thêm. Unit/mock không chứng minh đường chạy live
startup/resume khi dịch vụ mất kết nối, nên đã chuẩn bị:

`runs/benchmark-guard-preparation-20261113-02/plan.json`
(giữ preparation-01 cũ;source thay do thêm script chuẩn bị nên plan mới khóa hash).

Smoke sẽ giữ lab lock, kiểm không runner khác và image/container pin, rồi:

- Fresh start khi Batfish bị dừng: main runner thật ghi infrastructure-stop,
  không tạo trial/gọi solver/model; finally restore lab thật.
- Resume: seed **completed summary gốc** trong run smoke mới, xác nhận skip;
  real-query readiness trước pending trial. Chỉ bước synthesis dùng fixture B0
  copy candidate/record đã lưu, được gắn nhãn fixture, không gọi SyNET. Sau
  probe, chủ động dừng đúng Batfish container; evaluator thật ghi connection
  refused; runner dừng trước repeat tiếp và finally restore lab.
- Finally ngoài cùng start lại Batfish và chờ real-query pass. Hai scenario là
  operational smoke, không đưa results/cost fixture vào benchmark chính thức.

Vì smoke chủ động stop/start Batfish và chạm lab, cần Terminal sudo. Chạy riêng:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash runs/benchmark-guard-preparation-20261113-02/run-in-terminal.sh
```

Đọc `runs/benchmark-guard-live-20261113-01/summary.json`, hai scenario,
`infrastructure-stop.json`/restore pointers, fresh root readiness và
final_Batfish_recovery. Console và exit code ở cùng prefix `.console.log`,
`.exit-code.txt`. Chỉ pass khi không solver/model, incident ghi đúng stage,
không trial tiếp, deep restore pass và source/data/index nguyên trạng. Script
không overwrite nếu output/log tồn tại. Hiện **live smoke NOT_RUN**, không giả
kết quả từ91 unit tests. CLI và shell đã compile/bash-n.

## Phục hồi76 outage trials: đủ artifact và identity cố định

Plan tái lập: `runs/evaluator-resolution-preparation-20261113-03/recovery-plan.json`.
Script chuẩn bị `scripts/prepare_evaluator_resolution.py --out <run-moi>` không
có model/solver/lab; scope/group commands xuất trước khi chạy sensitivity.

[Danh sách từng case/method/repeat và hành động](../../results/evaluator-resolution-20261113/recovery-plan.csv):

- **18 B0:** đủ router configs khớp evaluated configs gốc, record/model.json/
  mapping/solver.log/topology.logic/requirements.logic đầy đủ; không cần chạy
  solver để chấm lại. Không gán token0 hoặc đo lại solver.
- **18 B1:** đủ source/evaluated configs, request/raw-response/record. Parse lại
  raw response cho đúng tập router thu được byte-equal candidate; không cần
  model. **0/36 trial thiếu artifact**.
- **40 agent:** config/raw-response đầy đủ, records liên tục0..vòng cuối.
  36trial dừnground0 (18A1+18A2 path),3A2 eBGP05 dừnground1,1A2 eBGP04
  repeat2 dừnground2. Còn195repair chưa sinh (=36×5+3×4+1×3), không phải195
  kết quả fail hay195generation sẽ chắc chắn chạy.
- Cả76candidate khớp bản evaluator gốc. Không có summary/round đã hoàn tất bị
  retry trong primary; linkage từ run trước được giữ.

Bốn sensitivity đã có đủ evidence, cùng candidate bytes, code grader và
protected inputs tương thích để reuse: B0path01repeat0pass; B1path06repeat2fail;
A2path04repeat0round0fail; A2eBGP04repeat2round2parser env. Không lan pass/fail
sang repeat khác chỉ vì config giống nhau. Reuse có kiểm result hash và config
hash; kết quả vẫn trỏ run live riêng, không thay primary85env.

| Nhóm plan | Parent trials | Reuse đã xác minh | Candidate cần chấm mới |
|---|---:|---:|---:|
| B0 |18|1|17|
| B1 |18|1|17|
| Agent terminal candidate |40|2|38|

CLI `regrade_saved_trials.py` chỉ chấm candidate, không import/gọi generation
entry point. Nó khóa source/data/index, root real-query, timeout900s/evaluator,
dừng khi Batfish exception, finally hai deep restore. `completed` của nhóm là
hoàn tất inventory, không là mọi candidate pass. Chưa thực thi nhóm nào trong
lượt này. Các lệnh chuẩn bị **candidate-only**, không phải whole-agent rerun:

```bash
bash runs/evaluator-resolution-preparation-20261113-03/run-regrade-b0.sh
bash runs/evaluator-resolution-preparation-20261113-03/run-regrade-b1.sh
bash runs/evaluator-resolution-preparation-20261113-03/run-regrade-agents.sh
```

Mỗi script chỉ một outer sudo/pinned interpreter/exact session Git config;
output và console lần lượt prefix
`runs/evaluation-structured-regrade-{b0,b1,agents}-20261113-01`.
Nhóm agents chỉ40 saved terminal candidate, không feedback/model/repair mới.
Không tự chạy các lệnh này để vượt phase decision.

Nếu candidate agent full pass: supplementary endpoint của **chính vòng đã sinh**
có thể xác minh, giữ parent identity và vòng/cost gốc, tool replay cost riêng;
không suy các vòng sau hoặc sửa primary. Nếu fail/env và còn budget: cần whole
trial rerun **chỉ sau khi được phép**, initial input + tối đa5repair, new output/
parent/reason, không nối từ round cũ. Rerun từ đầu tối đa6generation/trial,
không dùng195 như ngân sách cắt ngắn hay policy phụ thuộc tổng budget.

40 command arrays exact ở
[whole-trial-commands-not-authorized.json](../../results/evaluator-resolution-20261113/whole-trial-commands-not-authorized.json).
Chưa chạy, chưa được phép thực thi. Runner hiện chỉ chọn repeat theo prefix,
nên command dùng `--repeat 1` trong child run mới và sidecar ánh xạ local repeat0
về **parent repeat0/1/2 gốc**. Không tính nó thành repeat thứ tư hoặc sample độc
lập. Nếu dùng manifest_preflight_command tạo trước child output, execution cần
thêm `--resume` trên **child manifest mới khớp**, không phải resume Vietnamese
manifest lịch sử. Không dùng --repeat3 để vô tình sinh lại cả ba original trial.

## Quyết định pha, freeze và bàn giao

**BLOCKED.** Freeze gốc/launcher chặn chuyển mode khi structured còn env;85
primary env vẫn giữ. Source guard trước đó và3 helper mới làm full source hash
khác; không resume Vietnamese continuation-01 (vẫn0 summary), không tạo manifest
Vietnamese READY hoặc chạy216trial khi chưa đủ điều kiện.

Quyết định cụ thể nhóm còn phải chọn/ghi nhận:

1. Giữ grading bảo thủ và báo coverage/disagreement, nhưng cho Vietnamese chạy
   như mode độc lập dù structured còn env: đây là **đổi phase gate**, không là
   đổi pass/fail, mẫu số hoặc sửa primary. Phải ghi decision và operational
   freeze mới/parent/delta trước216trial, giữ promptv1/model/dataset/settings.
2. Hoặc mở rộng/correct model/grammar semantics sau controlled dev evidence:
   đó là **grader version mới**, cần calibration/evidence/freeze mới và kế
   hoạch sensitivity phù hợp. Không hồi tố nhãn vào288result, không silently
   bỏ mandatory check. Việc strip command/ưu tiên một tool chưa được chấp thuận.

Ngoài quyết định này, live startup/resume guard smoke còn pending Terminal;
không lẫn với root readiness/full replay8checks đã đạt. Chưa có căn cứ đánh dấu
READY, nên không cung cấp lệnh Vietnamese dùng freeze chưa được chốt.

[Source delta](../../results/evaluator-resolution-20261113/source-delta.json)
xác nhận không file grader nào đổi; so với operational proposal-02 chỉ thêm3
script độc lập. Prompt/model/data/oracle/reference và index không đổi. Fixture
và tests nhỏ được version hóa; raw wrapper snapshots, plans,logs ở runs giữ local.

README, audit trước và progress được cập nhật liên kết trạng thái này. Danh sách
commit code/kết quả mở rộng từng file trong
`results/official-structured-20261112/commit-{code,results}-files.txt`, chưa stage.
91unit/contract tests,compile,CLI-help,bash-n vàgit diff --check đạt; đây không là
live smoke đã pass. Không Qwen/Vietnamese/full structured, không commit/push.


## Live guard đã xác minh — 2026-11-13

Run `runs/benchmark-guard-live-20261113-01/`, review độc lập tại
[guard-live-review.json](../../results/evaluator-resolution-20261113/guard-live-review.json):

- Fresh start: readiness thất bại đúng lúc dịch vụ bị dừng, incident before_trial,
 0trial/0fixture-synthesis/0solver-model; không tạo trial tiếp.
- Resume: skip completed summary gốc byte-equal; real-query readiness dưới
 root pass trước pending repeat1. Sau stop Batfish có Connection refused thật
 trong report evaluator, incident after_trial; dừng trước repeat2. Hai results
 là một completed seed + một fixture replay env, không là hai trial mới.
 Candidate fixture byte-equal sourceB0; không gọi SyNET/Qwen.
- Bốn deep restore đều pass: mỗi scenario six destroy2lệnh và triangle89lệnh;
 tổng182/182exit0; timestamp và đường dẫn từng deep summary lưu trong review.
- Finally Batfish recovery04:50:24+07:EUID0,pinnedvenv,version2026.11.09.3904,
 endpoint127.0.0.1:9996,query thật20route rows đạt.
- Protected/index/code khớp plan; primary results SHA256 không đổi. Không
 runner khác giữ lock khi review. Source/tài liệu được rà, không chạy Qwen.

Đóng blocker **live startup/resume/API-loss guard**. Giờ chỉ còn quyết định
nhóm về phase gate giữ conservative grading hoặc grader extension có
calibration/freeze mới. **Vietnamese vẫn BLOCKED**, không tự mở mode hoặc thay
nhãn primary. Bốn kết quả sensitivity trước vẫn giữ riêng. Không chạy nhóm
regrade76 hay whole-agent rerun trong lượt review này. Không sửa code sau plan;
91unit/contract tests trước đó vẫn là kết quả test liên quan;diffcheckđạt.

## Quyết định thay phase gate — 2026-11-13

Người dùng đã chọn hai mode chạy độc lập, giữ nguyên grader/oracle/pass-fail/env.
Các kết luận BLOCKED do structured env ở trên là lịch sử, được thay bởi
[readiness Vietnamese và freeze mới](vietnamese-independent-20261113.md).
Live guard không đổi; recovery76 vẫn riêng, chưa thực thi. Freeze mới pending
root preflight vì sudo cần mật khẩu; không coi phép đổi gate là readiness pass.
