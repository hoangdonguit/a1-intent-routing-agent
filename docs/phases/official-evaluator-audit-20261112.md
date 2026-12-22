# Audit bộ chấm structured chính thức — 2026-11-12

**Vietnamese BLOCKED do coverage/disagreement và quyết định freeze/chuyển pha.**
Đã xác minh nguyên nhân outage, phục hồi Batfish đúng pin và hoàn tất8/8 full
replay assertions đúng kỳ vọng dưới root; hai restore thật đều pass. Không còn
blocker thiếu sudo/root readiness hoặc thiếu replay lab nhỏ. Xem kết quả ngày
2026-11-13 ở cuối báo cáo; các mục chuẩn bị/chờ sudo bên dưới là lịch sử trước
lượt chạy này. Không Qwen/Vietnamese/full structured rerun, không đổi nhãn,
results/summary chính thức hoặc Git index.

## Nguồn và bảng85 lỗi

Primary: `runs/evaluation-official-structured-continuation-02/results.json`;
SHA256 `cad45b0b6cfce07e2b4cf697abca16165c6e6c63e6f16199f49b20887a514980`.
255 symlink dẫn đến191 completed trial của structured-03 và64 của continuation-01;
33 completed trial còn lại ở continuation-02. Đối chiếu lại summary với results
khi lập bảng; không dùng copy kết quả chưa resolve symlink.

Run audit mới: `runs/evaluation-evaluator-audit-20261112-01/`.
Bảng từng case/method/repeat/repair index/phiên/thời điểm/record/report:
[environment-errors.csv](../../results/official-evaluator-audit-20261112/environment-errors.csv).
B0 không có repair index, ghi trống/N/A; không tự gán là generation0.
Cột last_lab_command_at là lower bound; report mtime là upper bound của lần
truy vấn lỗi, **không phải timestamp API chính xác**. PyBatfish report cũ không
lưu request start/end; không bịa độ chính xác còn thiếu. Docker timestamp có
cho query cuối thành công, đối chiếu bằng snapshot name.

| Nguyên nhân primary | Số trial /85 | Method, ca, vòng |
|---|---:|---|
| Connection refused |76|18 B0 +18 B1 +18 A1 +22 A2; toàn72 path, eBGP04 A2 repeat2 round2, eBGP05 A2 repeat0/1/2 round1|
| Parser static next-hop /32 |3|static05 A2 repeat0/1/2 round2|
| Parser no bgp deterministic-med |3|eBGP01 A2 repeat0/1/2 round1|
| Batfish/lab disagreement |3|eBGP03 A2 repeat0/1/2 round1|

Script tái lập offline: `scripts/audit_official_evaluator.py --out <run-moi>`.
Inventory/attempts/session boundaries đầy đủ ở `timeline/` của audit run;
observations/error/disagreement đầy đủ ở `timeline/environment-details.json`,
không đưa bản raw lớn vào Git. Mỗi terminal error chỉ đếm một lần, không đếm
lại check trong reports con và top-level checks.

## Outage: nguyên nhân đã xác minh và phần chưa biết

| Phiên vật lý của primary record | Batfish attempts | Refused | Lần cuối query thành công | Lần đầu refused |
|---|---:|---:|---|---|
| structured-03 |220|0|eBGP03 A2 repeat2 round1; Docker query kết thúc10:34:11.710+07, report10:34:11.809|Không có trong primary của phiên|
| continuation-01 |43|43|Không có trong phiên|eBGP04 A2 repeat2 round2; sau lab14:44:01.667, report14:44:07.153+07|
| continuation-02 |33|33|Không có trong phiên|path04 A2 repeat0 round0; sau lab17:16:47.431, report17:16:52.651+07|

Attempts là các vòng thực sự gọi Batfish, không gồm JSON/syntax gate fail;
query thành công không đồng nghĩa candidate pass. structured-03 có parse-warning
và disagreement nhưng API/query vẫn hoàn tất. Thời điểm lỗi cuối phiên01:
16:47:31.322; phiên02:17:41:10.179. Chi tiết từng boundary có path/snapshot
trong [sessions.json](../../results/official-evaluator-audit-20261112/sessions.json).
Các trajectory dở từng restart không bổ sung một primary trial; hai thư mục dở
được giữ, không dùng để chọn kết quả tốt hơn.

Bằng chứng trước phục hồi:

1. Docker inspect: container ID
   `0d77afc290cbb6514bc61abdd875269a1313f4d88bdb1e62672fe3b491027255`,
   StartedAt2026-11-11T06:40:02Z; FinishedAt2026-11-12T05:42:33.412Z
   (=12:42:33.412+07); ExitCode143, OOMKilled=false, RestartCount0,
   HostConfig.RestartPolicy.Name=`no`.
2. Journal:12:42:33.002 systemd **Stopping docker.service**;
   12:42:33.003 dockerd **Processing signal 'terminated'**;
   12:42:33.426 event xóa task của đúng container ID trên;
   12:42:43.096 **Daemon shutdown complete**.
3. Wtmp/journal boot history: máy shutdown12:42:43, boot13:03:40;
   shutdown14:25:31, boot14:32:34; shutdown16:50:36, boot17:14:36.
   Hai continuation có refused sau các lần boot; inspect trước phục hồi vẫn có
   StartedAt từ11/11, nên container chưa được start lại trong hai phiên đó.
4. Docker log cuối trước shutdown có snapshot name của eBGP03 A2 repeat2
   round1: `a1-87bf3444671fea7b0891433f53f5d0efd62bb4599fe763d44a34e51a7f986a7a`;
   upload03:34:09Z và query cuối kết thúc03:34:11.710Z. Không có query mới sau
   boot để chứng minh readiness trước các continuation.

Kết luận: Docker dừng trong shutdown của máy, Batfish không tự restart với
policy hiện tại, và quy trình resume không khởi động/chờ sẵn sàng cho nó. Đây
là chuỗi nguyên nhân có nhiều nguồn corroboration, **không suy chỉ từ exit143**.
Chưa xác định người/process yêu cầu shutdown của máy; không có bằng chứng OOM
hoặc Batfish crash trước shutdown. Historical `docker events` trả rỗng (buffer
không còn), không dùng sự vắng events để phủ nhận journal/wtmp.

Evidence local: `runtime-before-{0..4}.json`, `docker-shutdown-journal.json`,
`boots.txt`, `last-query-log-excerpt.txt` trong audit run. File0 inspect,1 toàn
Docker log,2 events,3 wtmp,4 sudo check. Raw logs lớn giữ local.

Code frozen cũ chỉ kiểm Ollama trước Qwen; không có Batfish startup/real-query
readiness khi bắt đầu/resume. Agent dừng trajectory ở env nhưng vòng case/method
bên ngoài tiếp tục; vì vậy76 lần chấm bị outage được tích lũy. Launcher chỉ chặn
chuyển mode sau khi toàn structured kết thúc. Lifecycle destroy/reset chỉ nhắm
lab container, không start Batfish; grep script không có thao tác phục hồi nó.
Wrapper continuation không được lưu đầy đủ trong artifact, nên không khẳng định
mọi câu lệnh người dùng đã gõ; trạng thái inspect và report chứng minh dịch vụ
không được phục hồi trước hai phiên đã xét.

## Sáu parser errors và ba disagreement

Bảng từng repeat, các thuộc tính, tool statuses và evidence:
[nontransport-properties.json](../../results/official-evaluator-audit-20261112/nontransport-properties.json).

- **static05 A2 r2,3 repeat:** syntax_checker pass (vtysh+daemon load);
  lab fail; Batfish initIssues/parse_warnings env tại R3 line21 của snapshot:
  `ip route 192.168.3.0/24 192.168.3.10/32 1`. Dòng trong candidate gốc được
  giữ nguyên; lexical wrapper thêm4 dòng nên line number snapshot khác candidate.
  Đây là Batfish parser coverage gap với lệnh được FRR gate chấp nhận, không là
  API outage. Syntax accepted không chứng minh next hop/route hoạt động: lab
  violation đồng thời được giữ. Chưa có bằng chứng để đổi thành FRR syntax fail.
- **eBGP01 A2 r1,3 repeat:** FRR syntax pass, lab fail;
  `no bgp deterministic-med` không được Batfish nhận diện trên6 router,
  initIssues/parse_warnings env. Không xóa dòng hoặc đổi snapshot normalization
  để làm pass. Native FRR acceptance và Batfish warning là hai sự kiện riêng.
- **eBGP03 A2 r1,3 repeat:** syntax pass, lab fail, Batfish pass;
  mỗi repeat có21 property bất đồng:15 prefix presence +6 reachability.
  Các route JSON của lab không có remote BGP prefix, còn routes-4.json của
  Batfish có. `converged-neighbors.json` thấy21 configured peer đầu mối đều
  peerState=`Policy`; repeat0/2 có14 Established+7 Active, repeat1 có12
  Established+7 Active+2 Idle. Candidate có thêm peer không kết nối đúng,
  thiếu import/export policy và không có `no bgp ebgp-requires-policy`.
  Đây là bằng chứng candidate mắc policy/peering trên FRR, đồng thời mô hình
  Batfish dự đoán route/forwarding khác lab; không phải connection outage.
  Vai trò chính xác của default policy so với các peer thừa chưa được cô lập
  bằng controlled dev experiment. Giữ nhãn env do combiner bảo thủ, không chọn
  lab để tự đổi fail hoặc Batfish để tự đổi pass.

Ba representative round được chạy lại Batfish-only nguyên byte ở run mới:
static05 vẫn parser env, eBGP01 vẫn parser env, eBGP03 vẫn Batfish pass. Điều này
xác nhận lỗi không biến mất khi restart service, không chứng minh lab mới đã
được replay. Không dùng các kết quả này thay nhãn primary.

## Khôi phục, sửa vận hành và ảnh hưởng freeze

Đã start **existing container** bằng digest khóa, không pull/recreate, không đổi
restart policy/global config. Check image ID và loopback binding trước start:
`batfish/batfish@sha256:105a13d2f6581c7eb82cc36c413c09cdb81044f210f9155f5bf1d148aa726dbb`,
image ID `sha256:b77e52fd1ab80efcb33b47b3405bf8d899a14edc5d536ba679a77e9838c68dc9`.
Lúc21:12:52+07, pinned venv/PyBatfish trả version2026.11.09.3904,
initIssues rỗng và20 route rows của reference dev_static_01 qua127.0.0.1:9996.
EUID1000, **chưa phải root context của run chính thức**.
[recovery-summary.json](../../results/official-evaluator-audit-20261112/recovery-summary.json).

Sửa giới hạn ở vận hành:

- `scripts/batfish_health.py --start`: chỉ start đúng existing pinned container,
  chờ real-query readiness có timeout; không tự restart trong một benchmark.
  `--query` kiểm version, initIssues và routes của reference dev trong network
  readiness riêng; không gọi model hoặc reset lab.
- `evaluator_health.require_batfish`: worker subprocess có timeout45s, lưu
  command/stdout/stderr/query report; lỗi startup chặn **trước trial/generation**.
- Runner kiểm readiness trước mỗi trial mới (kể cả sau resume skip). Sau một
  terminal `batfish_environment` exception, lưu `infrastructure-stop.json`, giữ
  summary env, dừng campaign và chạy finally restore; không sinh trial tiếp.
  Parser coverage/disagreement không bị đổi thành transport outage. Trajectory
  và feedback policy không đổi; không tự retry candidate/model.

Không sửa benchmark_evaluator.py, batfish.py, verifiers.py, evaluation.py,
protocol policy, oracle/reference, prompts, model/options, repair policy hoặc
cách combine/chấm. Guard có thêm truy vấn vận hành, overhead đó tách ngoài
trial chính thức cũ; không gán chi phí này vào token/thời gian primary.

Source hash của run_benchmark.py đổi và thêm4 file source. Vì manifest hash toàn
source tree, **không thể --resume Vietnamese continuation-01 bằng runner mới**.
Không sửa manifest/freeze cũ để né mismatch. Operational freeze proposal mới:
`runs/evaluation-evaluator-operational-freeze-20261112-02/`, status BLOCKED,
manifest-only Vietnamese mới; mọi field ngoài hashes bằng frozen manifest cũ.
[freeze-delta.json](../../results/official-evaluator-audit-20261112/freeze-delta.json)
liệt kê hash cũ/mới và chứng minh grader/settings/index không đổi. Đây chưa là
quyết định mở benchmark, chưa có generation mới.

## Replay nhỏ đã làm và replay lab đã chuẩn bị

Selection bốn candidate được ghi trước mọi query, đại diện phiên01/02 và nhóm
BGP/path; không chọn lại theo kết quả:

| Candidate | Vòng | Nguồn vật lý | Batfish-only mới | Kỳ vọng full replay |
|---|---:|---|---|---|
| eBGP04 A2 repeat2 |2|continuation-01|env parser|env parser + lab fail|
| path01 B0 repeat0 |N/A|continuation-01|pass|pass|
| path04 A2 repeat0 |0|continuation-02|fail|fail|
| path06 B1 repeat2 |0|continuation-02|fail|fail|

Batfish-only run: `runs/evaluation-evaluator-batfish-replay-20261112-01/`.
Có11 check:4 candidate trên,2 reference+2 seeded fault (eBGP04/path01),3
representative diagnostic ở mục trước.4/4 reference/fault assertions đạt,
11/11 không có transport exception; candidate/diagnostic tổng cộng3 parser env
được giữ. Summary status pass chỉ là connectivity/control assertions, **không
là full evaluator/lab pass**. [Bảng nhỏ](../../results/official-evaluator-audit-20261112/batfish-replay-summary.json).

Phát hiện mới trong sensitivity: eBGP04 A2 repeat2 round2 còn chứa
`no bgp deterministic-med`; khi dịch vụ sống, Batfish trả parser env.
Outage đã che lỗi coverage này trong primary. **Không tăng85 thành86 hoặc
đổi nguyên nhân/nhãn trong bảng primary.** Plan Batfish-only ban đầu giữ kỳ vọng
lab-derived fail; trước full lab replay, kỳ vọng mới được công khai thành
known parser env dựa vào report mới, không thay selection/candidate/đáp án.

Plan full lab mới:
`runs/evaluation-evaluator-replay-preparation-20261112-02/plan.json`;
status prepared, full_lab_replay=not_run, root_context=not_verified.
Khóa hash nguyên candidate, primary summary/record, index/source/interpreter;
2 reference pass và2 fault fail đúng property/device ở cả lab/Batfish chạy
trước4 candidate. Có kiểm root real-query readiness đầu run, lock lab,
isolation inventory và finally six destroy + triangle reset, đọc deep summary.
Kỳ vọng env của eBGP04 phải đúng parse_warnings, không có batfish_environment;
assertion pass không được diễn giải thành candidate pass.

Sudo noninteractive hiện trả `a password is required`. Lệnh Terminal đã bash -n,
chỉ một outer sudo, exact GIT_CONFIG safe.directory trong phiên, không global
config/sudoers và không nested sudo:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash runs/evaluation-evaluator-replay-preparation-20261112-02/run-in-terminal.sh
```

Output: `runs/evaluation-evaluator-replay-live-20261112-01/summary.json`;
log: `runs/evaluation-evaluator-replay-live-20261112-01.console.log`;
exit code: `runs/evaluation-evaluator-replay-live-20261112-01.exit-code.txt`.
Không overwrite/resume nếu output/log đã tồn tại. Root readiness artifact nằm
`root-readiness/`, từng vòng giữ source hash/parent_record trong plan và result
trong thư mục label. Không có Qwen hoặc generation nào trong script.

## Quyết định pha và phạm vi bổ sung nhỏ nhất

**BLOCKED**, không đưa lệnh chạy Vietnamese trong lượt này. Điều kiện còn thiếu:

1. Chạy8 prepared full-evaluator checks trên root, kiểm từng result/expected
   target, root endpoint/version/query, fresh lab, hai deep restore pass và
   integrity; không chỉ dựa exit0 hay summary pass có fixture.
2. Giải quyết quyết định phương pháp với coverage/disagreement còn tái hiện.
   Với parser: native FRR syntax/load/RIB bằng fixture dev và calibration nếu
   muốn đổi parser/version/normalization. Với BGP: controlled dev peering/policy
   variant, show bgp/running-config/routes + Batfish cùng input để cô lập default
   policy; không sửa prompt từ evaluation. Nếu đổi grading phải freeze/evidence
   mới, báo results version riêng; không áp hồi tố lên primary.
3. Chốt operational freeze và policy chuyển mode phù hợp. Rule cũ assert không
   có env trong primary trước chuyển mode, mà85 env vẫn phải giữ. Phục hồi
   service hoặc8 expected assertions không tự bỏ rule này. Cần quyết định ghi
   rõ primary/sensitivity và coverage, rồi output Vietnamese mới có parent/link
   (continuation-01 hiện0 summary); không lách --resume hoặc sửa manifest cũ.

[Danh sách85 lượt và hành động tối thiểu](../../results/official-evaluator-audit-20261112/supplement-scope.csv):

- Trong76 outage trial: **36 B0/B1** (18 mỗi method) chỉ cần chấm lại nguyên
  candidate để có supplementary endpoint của thuật toán đã sinh đủ; không chạy
  lại solver/Qwen, không thay token gốc. Chấm phí/tool time mới riêng.
- **40 agent** (18 A1+22 A2) dừng trước repair5, còn195 repair chưa sinh.
  Regrade saved terminal candidate chỉ giải thích vòng đó. Nếu nó fail/env,
  không thể suy full trajectory hay milestones: muốn trajectory đầy đủ phải
  explicit infrastructure rerun **toàn trial** với initial input và5 repair,
  output/parent/reason mới; không nối model từ round cũ hoặc chọn best-of.
  Nếu saved candidate full pass, supplementary endpoint tại vòng đó có thể xác
  minh mà không bịa repair sau; vẫn là sensitivity, không sửa primary.
- **9 coverage/disagreement A2** cũng dừng sớm, còn33 repair chưa sinh; đây
  không là transport retry ngẫu nhiên. Restart service không giải quyết chúng.
  Chỉ khảo sát sau quyết định coverage/grading; nếu được phép chạy lại phải
  whole trial/new freeze khi grading đổi. eBGP04 trong40 outage agent cũng đã
  lộ parser gap nên không mặc định full rerun là đủ.

Đây là phạm vi đề xuất, không phải ủy quyền tự chạy thêm. Giữ mọi repeat và
primary case/method pairing; báo sensitivity riêng, không thay bảng chính thức.

## Kiểm tra và Git

87 unit/contract tests đạt, gồm startup fail→0 trial, mid-trial outage→không
trial tiếp, parser coverage khác outage, fault target đúng device ở cả tool.
CLI compile, manifest-only và bash -n đạt; git diff --check đạt. Batfish-only
là tool thật, full lab/root còn NOT_RUN; không gọi các unit checks là lab pass.

README/progress/runbook cập nhật. Hai danh sách commit đề xuất trong
`results/official-structured-20261112/commit-{code,results}-files.txt` được cập
nhật từng file; Giữ index SHA256
`aebe0625e7f584fc8fa1215fc03de61c44b262b36993f4d01ccb09794b20071c`.
Raw logs/observations/snapshots/plan runtime ở runs bị ignore; bảng nhỏ/provenance,
prompt thực nghiệm và script tái lập được giữ trong danh sách. Chưa commit/push.


### Kiểm tra bàn giao — 2026-11-13

02:56:47+07: lock và process scan xác nhận không runner khác; version/initIssues/
routes reference thật vẫn pass ở user/pinned interpreter; sudo -n vẫn cần mật
khẩu. Evidence `runs/evaluation-evaluator-audit-20261112-01/final-check-20261113/`.
Plan preparation-02 thay preparation-01 (bản cũ giữ nguyên) để khóa thêm toàn bộ
public/oracle/benchmark data và đặt timeout900s cho mỗi subprocess evaluator.
Không đổi grader/selection/expectations. Dùng đúng Terminal script preparation-02;
full replay live-01 chưa tồn tại. Operational freeze proposal-02 thay proposal-01
chỉ vì hash của replay script đổi; cả hai vẫn BLOCKED.


## Full replay đã xác minh — 2026-11-13

Run `runs/evaluation-evaluator-replay-live-20261112-01/`: exit-code0,8/8
assertion đúng kế hoạch, first_error=null. Đã đọc từng result và evidence, so
hash candidate gốc với evaluated configs; không chỉ tin summary pass.

| Đối tượng | Kết quả thật | Bằng chứng/ý nghĩa |
|---|---|---|
| Reference eBGP04 và path01 |2 pass|syntax+lab+Batfish đều pass|
| Fault eBGP04 và path01 |2 fail đúng target|Cả lab/Batfish bắt prefix leak và traffic:2:reachability; đúng device khi target chỉ định|
| eBGP04 A2 repeat2 round2 |environment_error|FRR syntax pass,lab fail,Batfish parser gap; không còn connection exception|
| path01 B0 repeat0 |pass|Đủsyntax+lab+Batfish; chỉ supplementary endpoint, primary vẫn env|
| path04 A2 repeat0 round0 |fail|Lab vàBatfish fail; không sinh tiếp repair|
| path06 B1 repeat2 round0 |fail|Lab vàBatfish fail; không gọi lại Qwen|

Root readiness03:08:11+07:EUID0, đúng pinned venv, endpoint127.0.0.1:9996,
version2026.11.09.3904,initIssues rỗng và20route rows. Không thiếu evidence
được trỏ từ checks. Không có batfish_environment exception trong8result.

Hai deep restore thuộc đúng run này:
- Six destroy pass03:13:16,2/2commands exit0 tại
  `runs/sixrouter/evidence/20261113T031315-439597+0700-six-destroy/summary.json`.
- Triangle reset pass03:13:32,89/89commands exit0 tại
  `runs/triangle3/evidence/20261113T031316-046186+0700-reset/summary.json`.

Independent review xác nhận protected data/primary results/index, source code và
candidate bytes bằng prepared plan; inventory ngoài lab không đổi theo run
summary/inventory. Không còn runner giữ lock khi review.
[Review với từng result/target/evidence/hash restore](../../results/official-evaluator-audit-20261112/live-replay-review.json);
raw review local `runs/evaluation-evaluator-replay-review-20261113-01/review.json`.

Đóng blocker khôi phục dịch vụ, root execution context và small live replay/
restore. **Không mở Vietnamese**: parser coverage và bất đồng BGP còn, primary
85env phải giữ và policy chuyển mode cũ vẫn chặn; operational freeze mới chưa
được quyết định mở chạy. Không tự đổi grader, đổi rule hoặc dùng summary pass
của replay để thay endpoint chính thức. Full replay pass là đúng8assertions,
bao gồm một candidate được kỳ vọng coverage env; không phải8candidate pass.

Lượt review này chỉ đọc evidence và cập nhật tài liệu/kết quả nhỏ; không sửa
code sau plan, không cần chạy lại87unit/contract tests đã đạt. git diff --check
đạt, Git index giữ nguyên; chưa commit/push hoặc gọi model.


## Rà cuối chín lỗi và kế hoạch76trial — 2026-11-13

[Rà soát chi tiết](evaluator-resolution-20261113.md) đã xác minh rawoutput không
bị Python làm mất; giữ6grammar gaps và3disagreement do lab chưa hội tụ/model
semantics.36B0/B1 đủartifact,40agent còn195repair chưa sinh; exact plans và
lệnh candidate-only córeuse4verified results được chuẩn bị.91tests đạt; live
startup/resume/API-loss smoke qua main runner còn pending Terminal sudo.
Không thay288primary hoặc mở Vietnamese; quyết định phasegate/grader vẫn thiếu.


### Guard smoke đã hoàn tất — 2026-11-13

Live startup/resume/API outage guard đã kiểm chứng2/2scenario,4deeprestore
pass182/182commandexit0 vàBatfish phục hồi đúngpin dướiroot. Primary/index/code
khôngđổi;khôngsolver/model. [Review](../../results/evaluator-resolution-20261113/guard-live-review.json).
Không còn blocker liveguard;chỉ còn quyết định phasegate/grader/freeze nêu ở
[báo cáo rà cuối](evaluator-resolution-20261113.md). Vietnamese vẫn BLOCKED.
