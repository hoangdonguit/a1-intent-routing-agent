## Coverage R2 và đối chứng mới — 2026-11-24

## Pre/post study-08 đã xong — 2026-12-06

Không chạy lại launcher:controlđạtfullpass181,treatmentno-progress/cycle,
restorepass. Cyclekhôngruntool,parenttreatmentgiữnguyên làhànhviđúng.
[Báo cáo kếtquả](../phases/bgp-plan-study-20261120.md#prepost-pilot-hoàn-tất--2026-12-06).
Counterexample expected=false nhưngmodelchọnpermit làlỗiquyếtđịnhquan sát,
chưa chứngminh nguyênnhân haycầnđổi grader.

## Pre/post study hiện hành — 2026-12-06

Không chạy lại v6. Study mới-08 yêu cầu2controlhẹp đạt trước khi gọi model;
sourcehash/coverage/disagreement không được bypass. Candidate bịtừchối
giữparent;mọiproposal có raw/IR/decision/evidence. [Lệnh một lần,summary
vàrestore](../phases/bgp-plan-study-20261120.md#bgp-patch-admission-theo-điều-kiện-trướcsau--2026-12-06).
Các lệnh đang có ởsectioncũ làhồsơlịchsử.

## Inline v4: output allowance và import location — 2026-12-05

Đã triển khai `unified-public-bgp-inline-v4` riêng. Model/digest4B,
context12288,schema,prompt,renderer,grader giữ nguyên v3. Hai delta công bố:
num_predict3072→4096 áp như nhau cho cả2ca/B1/A1/A2;A2 bổ sung path đến
rule exact-prefix đầu tiên hoặc default đang DENY import tại router/peer.
A1 vẫn literalFAIL;không đổi action giúp model,không ghi đè raw/runv3.

12unit/contract tests đạt. Đã kiểm26repairpayload từ13artifact lỗi thật,
cảA1/A2 đều vừa context thật với reserve4096,margin64;maxprompt6602.
4096là ngân sách thử mới,chưa đảm bảo mọi output hoàn tất. Hai thay đổi
cùng lượt không tách được tác động nhân quả,không kết luận tốt hơn trước
khi đo. Không thêm chỉ dẫn FRR vào prompt.

8nativecontrols v3 tái sử dụng sau đối chiếu toàn bộ source/config/evidence
hash và xác nhận cùng function schema/materialize,không chạy lạicalibration.
Run`runs/unified-dev-inline-v4-20261205-01` đãfreeze,0modelcall.
Evidence:`results/unified-inline-v4-preparation-20261205/summary.json`.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_inline_v4.sh run
```

Pilot6quỹđạo,max26call,không eval. Sudo cần mật khẩu Terminal. Có thể tốn
hơn đợtv3(103phút);không có cam kết hoàn tất dưới2giờ. Dừng ở biêncandidate
vàrestore bằng `bash ops/run_unified_dev_inline_v4.sh stop`;kiểm
`bash ops/run_unified_dev_inline_v4.sh status`,chỉ tắt khi safe_to_power_off=true.
Tiếp tục bằng `bash ops/run_unified_dev_inline_v4.sh resume`. Mất điện giữ
inflight để audit,không xóa marker. Sau pilot đo completeness/materialization,
renderedsyntax,mandatoryfullpass vàstagnation riêng;không chọn kết quả đẹp
hoặc thay scoreprimary.

## Pilot inline v3 hoàn tất — 2026-12-01

6/6quỹđạo:0pass/6fail/0E,13modelcall,restorepass,khônginflight.
Evidence:`results/unified-inline-completed-20261201/summary.json`.
BGP01:7output đều done_reason=length,eval_count=3072;output bị cắt trước
materialization. Đây là giới hạn outputbudget thực tế,chưa là kết luận model
không sửa được routing. Contextfit trước call không chứng minh output đủ dài.

BGP02:6output hoàn chỉnh đều materialize được và có rendered syntax pass
(4lần kiểm mới,2record tái dùng verdict candidate giống). Không còn lỗi ID
policy. Native/Batfish/export chưa chạy vì necessaryguard bắt
all_local_imports_blocked đối với LAN cần nhận tại router transit.
Không gọi syntax rendered là rawFRR model hợp lệ,không gọi gatefail là
full-verifier run. Model có đổi output nhưng chưa sửa được lỗi mục tiêu.

13call mất khoảng103phút,57564input/34573outputtokens. Không chạy lại v3.
Bước kế tiếp phải tách hai nguyên nhân:kiểm outputbudget/contractsize cho
BGP01 trong phiên bản riêng;định vị import policy theo peer cho BGP02 dựa
trên IR thật. Không tự tăngbudget trong runđãkhóa,không sửa policy giúp model
và không mở rộng eval/72dev trước bằng chứng mới. Giữ kết quả âm và primary.

## Inline v3 calibration nghiệm thu — 2026-12-01

Đã đối chiếu artifact:8/8control đạt điều kiện;2positive đều fullpass cả
syntax/scope/native/Batfish/export.6negative bắt đúng lỗi mục tiêu:wrongASN
ở scope,missingpeer ở necessaryguard;BGP01 `leak` thực chất all-export-blocked
bị guard bắt;BGP02leak được native/Batfish/sender-export cùng bắt fail.
Không gọi guardfail là full-verifier run. Restorepass,khônginflight,freeze
hash hợp lệ. Đây là tính đúng công cụ/codec,chưa là thành công của model.

Evidence:`results/unified-inline-calibrated-20261201/summary.json`.
0modelcall;pilot6quỹđạo,max26call sẵn sàng bằng
`bash ops/run_unified_dev_inline.sh run` trong Terminal sudo. Không cần chạy
lại calibration. Sau pilot kiểm rawschema/renderedsyntax/fullpass vàstagnation
riêng biệt;không mở rộng eval hoặc sửa primary. Dừng/kiểm/tiếp bằng
`stop`/`status`/`resume` cùnglauncher.

## Contract full-plan inline — 2026-12-01

Đã triển khai `unified-public-bgp-inline-v3`,không sửa v1/v2 đã khóa.
Model chọn đầy đủ ASN,peer,originate và policy trực tiếp trong từng peer.
Không còn chuỗi tham chiếu import/export ID;policy gồm rules có thứ tự và
default rõ ràng. Renderer chỉ tạo tên policy/rule xác định từ nội dung để
hạ xuống FRR;không normalize/fold rule,không tự sửa quyết định mạng.
Đây là full synthesis từ public input,không dùng parent model cũ.

Initial/repair cùng schema full-plan;B1 một call,A1 literal FAIL,A2 lỗi thật,
max5repair,modelQwen3 4B/settings/budget3072 giữ nguyên. Inline contract
luôn gắn policy rõ ràng;không biểu diễn policy unattached,không tự chuyển
unattached thành allow/deny. Đây là giới hạn công bố của phương pháp mới.

8unit tests đạt;10codeccontrols offline bao gồm saiASN,self-neighbor,thiếu
peer/origin,leak,đảoaction,receiver-blocks/sender-allows;quyết định sai được
giữ nguyên để grader bắt. Unattached control bị từ chối rõ ràng. Positive
full-plan repaircontext3950/4260tokens vừa12288;đây không đảm bảo mọi output
model vừa3072tokens,output cắt vẫn fail và được giữ.

Evidence:`results/unified-inline-preparation-20261201/summary.json`.
Run hiện hành:`runs/unified-dev-inline-20261201-02`;bản-01 chỉ prepare,0call,
được giữ với note superseded sau sửa cách nhận target ASN lồng trong
protocol_scope.allowed_protocols. Không ghi đè manifest cũ.

**Chưa có calibration native hoặc model call của phiên bản mới.** Không dùng
control v2 để tuyên bố renderer mới đạt. Chuẩn bị8control native:positive,
exportdecisionfault,wrongASN,missingpeer ×2BGPdev;chỉ khi đúng verdict và
bắt đúng target mới freeze. Runner lock/health/STOP/inflight/restore giữ như
controller cũ;calibration thất bại không mở generation.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_inline.sh calibrate
```

Cần mật khẩu sudo Terminal;không gọi model. Launcher tự freeze chỉ sau khi
8controls đạt. Sau review calibration mới dùng
`bash ops/run_unified_dev_inline.sh run` cho6quỹđạo,max26call. Không chạy lại
v1/v2. `stop`/`status`/`resume` cùng launcher;đợi safe_to_power_off=true trước
tắt máy. Mất điện giữ inflight,audit thay vì xóa marker.

## V2 public-input: pilot âm tính hoàn tất — 2026-11-30

6/6quỹ đạo,0pass/6fail/0E,14call,4agentstagnated. Restorepass,khônginflight.
14/14schema đúng nhưng0/14materialization:prefix vẫn bị dùng làm policyID.
Chưa tới syntax/daemon/Batfish/lab/export; không gọi đây là lỗi Batfish.
Đã kiểm payload thật:A2 có path/router/peer/direction/observed và IDkhai báo.
Hai ca có repair củaA1/A2 trả cùng plan dù messages khác nhau;do đó bản sửa
feedback vận hành đúng nhưng chưa có cải thiện hành vi model quan sát được.

Evidence:`results/unified-v2-completed-20261130/summary.json` gồm hash từng
vòng,đối chiếuv1,A1/A2 vàtoken/thời gian. Không chạy lại runv2,không mở rộng
72dev/eval hoặc tiếp tục thêm lời khuyên FRR vào prompt. Giữ kết quả âm.
Bước nghiên cứu hợp lý tiếp là outputcontract tránh tham chiếu ID tự do
(ví dụ policy inline theo peer) hoặc đối chứng7B riêng với cùng contract;
chọn một giả thuyết,kiểm codec bằngcontrols trước và chốt ngân sáchcall nhỏ.
Đây là phương pháp mới,nếu triển khai cầnversion/run riêng;không chuyển
prefix thànhID bằng heuristic để cứu candidate,không chọn verdict tốt giữa
v1/v2. Các fullpass diagnostic trước vẫn giữ phạm vi staged,parent đã có.

## Feedback định vị v2 — 2026-11-30

Đã triển khai `unified-public-bgp-v2-located-errors` ở module/runner riêng;
không sửa nguồn đã freeze của v1. A2 nhận path trong IR gốc,router,peer ID/IP,
chiều import/export,giá trị sai và danh sách ID do chính model khai báo.
Không tự chọn ID thay thế,không đổi schema/renderer/prompt/model/settings.
A1 vẫn literal FAIL. Compiler chiếu từng router nên index trong PlanError cũ
không luôn là index toàn mạng;diagnostic mới đối chiếu trực tiếp IR gốc.

5test mới đạt và8contract/controller test chạy lại trên v2 đạt. Audit14raw
output v1:giữ nguyên output,cả14vẫn bị từ chối đúng,định vị đầy đủ lỗi
cross-reference;14payloadA2 đều qua bộ đếm context thật. Hai initial payload
byte-identical với v1.4control reference/fault tái sử dụng sau kiểm hash;
không chạy lại campaign/control đã hoàn tất.

Evidence:`results/unified-v2-feedback-20261130/summary.json`;raw/payload
chẩn đoán đặt cạnh summary. Pilot riêng
`runs/unified-dev-20261130-v2-01`:6quỹ đạo,max26call,đã freeze,0call mới.
Đây là kiểm chứng chất lượng feedback,chưa là hiệu quả tự sửa của model.
B1/A1 giữ cùng phương pháp; mọi verdict và chi phí mới lưu riêng,không chọn
kết quả đẹp giữa hai phiên. Không mở rộng eval/72dev lúc này.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_v2.sh run
```

Cần mật khẩu sudo trong Terminal;startup kiểm sức khỏe trước sinh.
Dừng mềm bằng `bash ops/run_unified_dev_v2.sh stop`,kiểm tra
`bash ops/run_unified_dev_v2.sh status`;chỉ tắt máy khi safe_to_power_off=true.
Tiếp tục bằng `bash ops/run_unified_dev_v2.sh resume`. Mất điện giữ inflight
để audit,không xóa marker. Không chạy lại v1.

## Pilot public-input 4B hoàn tất — 2026-11-25

Nguồn: `results/unified-controller-completed-20261125/summary.json`.
6/6quỹ đạo kết thúc:0pass/6fail/0environment_error;14call thực,4agent
dừng stagnated. Restore pass,không inflight. Không chạy resume run này.

14/14raw IR qua JSON Schema nhưng0/14qua materialization: model đặt prefix
vào peer.import/export thay vì ID policy đã khai báo. Ví dụ tham chiếu
`192.168.1.0/24`,trong khi ID khai báo là `policy-192-168-1-0-24`.
Chưa render FRR, chưa chạy syntax/daemon/Batfish/lab/export cho candidate;
các gate đó unavailable,không phải14lượt FRR fail. Không có sửa thành công.

A2 nhận lỗi thật nhưng chỉ `Undefined policy ID`: controller chuyển
PlanError thành str và làm mất thuộc tính path. Vì vậy chưa đánh giá được
hiệu quả feedback định vị trên lỗi này. Schema pass không kiểm cross-reference.
Model cũng originate prefix trên transit không nối trực tiếp; chưa đi tới
coverage/verifier để kết luận hành vi của các quyết định đó.

Bước tiếp: phiên bản riêng giữ path/router/peer/direction/observed và tập
ID thực do model khai báo trong lỗi cross-reference A2; A1 vẫn chỉ FAIL.
Kiểm contract bằng fixture lỗi thật trước pilot mới, không tự ánh xạ prefix
sang ID hoặc sửa policy giúp model. Không rerun cùng phiên bản;không thay
verdict gốc hoặc nâng model giữa run. Đối chứng7B nếu làm phải có output,
manifest và bộ đếm context7B riêng. Chưa mở rộng72dev/eval.

## Runner hiện hành sau BGP02 full pass — 2026-11-25

Campaign hybrid72 và native diagnostic đã hoàn tất; không chạy lại các lệnh
`run --max-calls 2` lịch sử bên dưới. Pilot tiếp theo dùng
`bash ops/run_unified_dev.sh run`:6quỹ đạo public-input4B,max26call.
`stop`/`status`/`resume` cùng launcher; chỉ tắt khi safe_to_power_off=true.
Sudo cần nhập mật khẩu trong Terminal. Nếu source/hash đổi hoặc có inflight,
dừng để audit, không sửa manifest/xóa marker để vượt gate.
[Phạm vi, bằng chứng và lệnh](../phases/bgp-plan-study-20261120.md#controller-public-input-thống-nhất--2026-11-25).

Syntax/scope/native pass nhưng Batfish E ở R2/H2: hai call prefix/witness mới
đều remove+add cùng prefix, hash candidate không đổi. Chưa sửa được coverage;
không bỏ thao tác add, không replay cùng candidate để tìm verdict thuận lợi.
[Receipt](../../results/dev-hybrid-preparation-20261124/summary.json).

Calibration mới16/16 đã đạt và freeze hoàn tất; không chạy lại calibration.
Runner `ops/run_dev_hybrid.sh`: bước tiếp theo
`run --max-calls 2`. Không resume primary hoặc diagnostic cũ bằng runner này.
`stop` đợi biên candidate và restore; `status` báo an toàn chỉ khi không lock,
không inflight, restore pass. Restore=not_run trước phiên đầu không xác nhận
trạng thái lab hiện tại. Mất điện giữ inflight để audit, không xoá marker rồi
tự sinh lại. [Lệnh chi tiết](../phases/bgp-plan-study-20261120.md#tiếp-tục-ba-mục--2026-11-24).

## Route-map thiếu dù FRR trả mã0 — đã xử lý gate ngày17/11

`The route-map ... does not exist` không đảm bảo returncode khác0. V8 có14peer
Established nhưng0prefix,17bất đồng BF/lab. Syntaxv2 kiểm final running-config;
BFv4 giữ coverageerror; runner lưu stop-reason vàrestore. Không chạy lại plan
v8 đã hoàn tất một phần sau đổi source. [Evidence và calibration](../phases/policy-reference-guard-20261117.md).

## Mất điện và timeout — cập nhật 2026-11-17

Batch v4 đã hoàn tất 72/72; không chạy `resume` cho batch này để cứu chẩn đoán
riêng. Sau mất điện, đã start đúng dịch vụ pin và hoàn tất chẩn đoán ở run mới,
giữ request chưa có response tại chỗ. [Hồ sơ](../../results/dev-v4-20261117/power-recovery.json).
Chín lỗi cuối v4 là HTTP timeout 300 giây. Ba request riêng với deadline 900
đã trả response sau 650–830 giây nhưng cấu hình vẫn fail: tăng timeout chỉ
khắc phục việc không nhận response, chưa khắc phục định tuyến. Không nhập
chúng vào kết quả gốc hay khai là full pass; chưa có lab cho chẩn đoán này.

## Bằng chứng mới ngày16/11

- `no bgp ebgp-requires` là abbreviation FRR chấp nhận nhưng pinned Batfish không
  nhận: hai dev A2 error có17bất đồng mỗi lượt. Giữ parser warning vàerror,
  không thay bằngfullpass; xem [failure audit](../../results/dev-acceptance-20261116/failure-audit.json).
- BF vàOllama hiện đã đượcstart lại đúng bản pin sauhealth stopped. Nguồn:
  `runs/batfish-recovery-20261116/report.json`,
  [model digest sauphục hồi](../../results/dev-acceptance-20261116/model-health-restored.json).
- 76service và9nonservice endpoint đều đã chấm lại riêng; còn7parsererror.
  [Summary85](../../results/structured-saved-recovery-20261116/all-85-summary.json).
- Batchdevv1 đã hoàn tất, có Static01 fail→repair→fullpass. Launcher v1 cũ
  có thể chặn vì helper mới; không sửa manifest đểresume. Dùngv4control mới.

> Hiện tại: verifierv3 đã có12lab controls và42dev regrade; launcher calibrationv2 cũ là lịch sử, không chạy lại sau đổi source. [Bằng chứng](../../results/acceptance-20261114/ebgp-calibration-v3.json).

# Tra cứu lỗi và giới hạn

Nguồn thao tác hiện tại; các báo cáo thí nghiệm liên kết bên dưới vẫn là hồ sơ gốc.
Không chạy lại launcher cũ chỉ vì thấy chữ BLOCKED trong một đoạn lịch sử.
Trước thao tác: giữ output cũ, kiểm tra manifest/hash, xác nhận không có runner khác.

| Triệu chứng | Xác nhận và nguyên nhân | Xử lý | Kiểm tra lại / bằng chứng |
| --- | --- | --- | --- |
| Batfish connection refused sau mất điện/resume | Dùng `runs/batfish-venv/bin/python scripts/batfish_health.py --help`, kiểm tra container/service/API mới. 76structured errors đã audit là service loss; không suy mọi error là cùng nguyên nhân | Theo [Batfish setup](../reproducibility/batfish.md); chỉ resume khi hash/health khớp. Chấm candidate mới ở output mới, giữ primary | [Audit](../phases/evaluator-resolution-20261113.md), `results/evaluator-resolution-20261113/recovery-plan.csv`; repair chưa sinh không được tự bổ sung khi chỉ replay candidate |
| Reset isolation fail khi Wi-Fi/route đổi | So sánh JSON routes trước/sau. Metric600→20600 hoặc linkdown là thay đổi thật, không chỉ thứ tự | Đã sửa so sánh theo multiset tại `isolation.py`; chỉ bỏ ảnh hưởng thứ tự, giữ metric/linkdown/duplicate. Ổn định host network rồi chạy run mới theo manifest | [VN environment errors](../../results/official-vietnamese-20261114/summary.json); không xóa assertion host-route để cứu pass |
| JSON hợp lệ nhưng FRR fail | Xem syntax-result, vtysh parser và daemon load từng router. Có lỗi invented keyword/self-neighbor/sai context | `frr_diagnostics.py` lấy dòng/lệnh lỗi thật; prompt generic có grammar được probe. Chỉ áp candidate qua syntax gate | [Dev remediation](../phases/dev-remediation-20261114.md), `scripts/probe_frr_guidance.py`; syntax-only không chứng minh routing |
| OSPF pass tăng nhưng static/path giảm với v4 | Đối chiếu cùng8dev/cùng settings, không trộn round với ca độc lập | Giữ v1 mặc định; không chọn v4 toàn bộ theo hai ca OSPF. Chỉ chọn recipe sau đối chứng mới | [26replay](../../results/dev-remediation-20261114/full-replay-summary.json), mỗi v1/v4 có3/8terminal pass |
| BGP Established nhưng không có prefix, peers báo Policy | Xem `show bgp ... summary json`, received prefixes và import/export route maps. BGP01 cũ14Established/14Policy/0received; runtime thiếu policy được chứng minh | Cấu hình phải có policy đúng semantics; không sửa candidate bằng reference. BF Cumulus không mô hình FRR traditional default policy đầy đủ | Calibration mới `runs/acceptance-20261114/ebgp-offline-02` và `ebgp-offline-v2`; v2 chặn falsepass; **v3 đã đối chiếu12lab controls, mô hình implicit-deny đúng trên direct IPv4**; inheritance/default khác vẫn chưa hỗ trợ |
| BGP Active/sai ASN/không hội tụ | Kiểm tra peer hai đầu mọi inter-AS link, remote-AS/fixed ASN/interface IP, trạng thái theo timeout60s | Sửa đúng cấu hình qua model feedback; phân biệt process chết với peer sai. Không gọi mọi Active là infrastructure | [Replay03](../../results/dev-remediation-20261114/full-replay-summary.json); calibration wrong_remote_as bắt fail; 12controls full đã có lab,restore đạt |
| Prefix leak/thiếu LAN dù session lên | Đọc RIB theo prefix/node và import/export in/out, network announcement, prefix-list order/default deny | Controls riêng thiếu import, export, cả hai và lỗi prefix; giữ network/convergence evidence. Không dùng ping thay kiểm prefix deny | `scripts/calibrate_ebgp.py`; [v3 calibration](../../results/acceptance-20261114/ebgp-calibration-v3.json), rồi dev trajectories theo README |
| Batfish/lab bất đồng, kể cả hai cùng fail | So canonical property_id từng check, không chỉ report.status. BGP01 có17 vàBGP02 có5bất đồng | Giữ combined environment_error. Guard v2 đánh dấu coverage không hỗ trợ, không rewrite snapshot, không ẩn raw predictions/warnings | `evaluation.py`, [full replay](../../results/dev-remediation-20261114/full-replay-summary.json); v3 đã đạt12controls, zero disagreements; historical errors vẫn giữ nguyên |
| `no bgp ebgp-requires-policy` đúng FRR nhưng BF warning | Pin parser Cumulus/FRR subset không nhận lệnh; đó là parser coverage, không kết luận cấu hình sai | Giữ env, dùng explicit-policy dev experiment có đối chứng; không bỏ parseWarning | [Dev report](../phases/dev-remediation-20261114.md), grammar/policy probe results |
| Output cắt ở2048 hoặc repair vượt8192 | Kiểm done_reason/output tokens và context guard; có bằng chứng input5197+3072+64=8333 | Thay context/output chỉ trong version dev mới; đếm đủ template, kiểm context thật từ API | [Dev report](../phases/dev-remediation-20261114.md); context12288 sửa được syntax/BF nhưng chưa full BGP pass |
| `sudo: a password is required` | `sudo -n true`; terminal credential khác phiên chạy công cụ | Chạy lệnh đã chuẩn bị trong Terminal riêng; không đưa mật khẩu vào log/chat. Không tự bỏ root/packet checks | `runs/batfish-venv/bin/python scripts/run_dev_acceptance.py check` đã thử; log mới trong `runs/acceptance-20261114/` |
| Frozen source changed/output exists | Manifest/hash hoặc output run đã có; đây là ngăn retry/overwrite, không lỗi cần xóa run | Giữ run, kiểm delta; prepare version mới với lý do, không sửa hash trong plan cũ | `source-and-git-baseline.json`, prepared control plans; không chạy evaluation để dò prompt |

## Tài liệu vận hành và hồ sơ gốc

- [Thực nghiệm/đóng băng](../reproducibility/experiments.md), [SyNET](../reproducibility/synet.md), [Batfish](../reproducibility/batfish.md).
- [VN primary](../phases/official-vietnamese-evaluation-20261114.md), [dev remediation](../phases/dev-remediation-20261114.md), [structured recovery](../phases/evaluator-resolution-20261113.md).
- [Bảng nghiệm thu](../acceptance/README.md): phân biệt đã xử lý, coverage còn mở và công việc cần sudo.

## Prefix-list có tồn tại nhưng vẫn leak — dev BGP v6

Lab/Batfish cùng bắt H2 prefix trên5router; config trước sửa có `EXPORT`
nhưng mọi neighbor vẫn `route-map ALLOW out`. TrênR4, EXPORT còn deny nhầm
LANH1. Đây là lỗi cấu hình sinh ra, không lỗi convergence hayparser. Xác nhận
bằng config model và RIB/prefix checks, không chỉ nhìn sự tồn tại prefix-list.
Hướng xử lý là model sửa đúng prefix và attachment outbound ở mọi phiên
thuộc intent; giữ policy inbound/phần prefix được phép. Kiểm lại syntax,
prefix allow/deny, reachability vàlab/BF cùngcandidate, không sửa grader.
[Bằng chứng full replay](../../results/bgp-peer-v6-20261117/lab-summary.json),
config gốc tại `runs/dev-bgp-peer-v6-20261117/dev_ebgp_prefix_02/candidate`.
Vòng sửa đangđược đo riêng; không coi hướng xử lý là đãthànhcông khi chưa đủtools.

## Peer ASN sai dù scope cũ pass

Round2R5remote-as60006 thay65006;scopev2 kiểm numericASN của directpeer từ
publictopology/fixedASNs. Không thaymandatorylab cho peering thực.
[Calibration vàimpact](../phases/bgp-round2-review-and-finish-budget-20261117.md).

## Frozen source changed ở labs/.../clab-*/.state.clab.yaml

Containerlab thay runtime khi deploy/reset.Sourcecollector đãsửa chỉloại thưmục
clab-* dưới labs,vẫn hash .clab.yml/startup/images.lock. Támreference02 giữpass,
reuseđãaudit sang03,chỉfaultcontrols cònthiếu.
[Evidence vàlệnh tiếp](../phases/readiness-runtime-freeze-fix-20261117.md).

## Health check báo runner khác dù workflow mới khởi động

Nếu health --start được gọi trong parent đang giữ experiment.lock, child tự tranh cùng khóa; không phải lockfile cũ. Xác nhận từ controller với `with acquire(...)` và health/report.json trước candidate đầu. Remediation lab18/11 đã đổi sang health --query dưới parentlock, vẫn giữ guard và fail-closed. Đã kiểm chứng realquery và subprocess/flock fixture; lần lỗi giữ0candidate. Không xóa experiment.lock hay kill runner không xác định. [Audit và lệnh recovery02](../phases/candidate-facts-remediation-20261118.md#sửa-lỗi-health-check-tự-tranh-khóa--2026-11-18).

## BGP output có cấu trúc nhưng sai context,thiếuinterface hoặcself-neighbor

Xác nhận bằng FRR parser/daemon report vàfilecandidate,không dựa vàoJSONschema. Survey7B mới vẫn mắc lỗi này; tăngtham số không chứng minh đã sửa. Contextcompiler opt-in chỉ giữliteralcommands rồi đổi context;không tự thêminterface/peer/policy. Rawverdict vàpipelineverdict tách biệt. Prefix-list/route-map witness làgiải thích tậpconhẹp,unknownunavailable,không thayBatfish/lab. [Evidence/controls vàlabpending](../phases/bgp-completion-work-20261118.md).

## BGP transitnetwork tạo bất đồng dùreferencegốc đạt

Reference cộng1nonconnectednetwork tạiR2 tái hiện2disagreements; removals trênsavedcandidate làm hếtbấtđồng nhưng vẫnfail. Adapterv5 ghi rõcoveragegap, khôngtựcoi model prediction làacceptance. Không xóastatement,không dùnglab đểđiềnroute vàoBatfish. Muốn hỗtrợsemantics này phải cóprojection đượccalibrate riêng, khôngtắtassertion. [Audit,patchv4→v5 vàimpactscan](../phases/bgp-semantic-calibration-completed-20261118.md).

## BGP origination / export / sửa lặp — 20/11

Đầu mối duy nhất của đợt mới: [báo cáo và launcher có checkpoint](../phases/bgp-plan-study-20261120.md). Receiver RIB thiếu prefix không đủ chứng minh no-export. CLI import-check-table đã thử không hỗ trợ; không coi JSON rỗng là pass. Vòng3–5 BGP02 lặp candidate, vòng4–5 chỉ khác đường dẫn feedback. Grader mới/renderer có10/10control đúng kỳ vọng, restorepass; pilot B1 đầu IR/syntaxpass nhưng labfail/BFcoverageerror, restorepass. Giữ coveragev5 và verdict lịch sử.

## BGP plan dừng ngay initial với tool_environment — 21/11

Phân biệt service down với `bgp_origination_coverage`. BGP01 B1/A1/A2 có cùng payload/options/candidate; syntaxpass nhưng labfail và nonconnected origin chạm guardv5. Không restart rồi retry các verdict đã đóng. A1/A2 chưa sửa vì frozen policy dừng trên environment/coverage. [Hash, nguyên nhân và launcher phần còn thiếu](../phases/bgp-plan-study-20261120.md#2026-11-21--bgp01-b1a1a2-đã-có-kết-quả-không-retry).

Cập nhật kết thúc21/11: Pilot hoàn tất nhưng0fullpass: kiểm tra `bgp_origination_coverage` và policy không gắn; A1/A2 dừngtrướcfeedback nên chưa đo tự sửa. Không restart/resume để sinh lại cùng verdict. [Kết luận và handoff](../phases/bgp-plan-study-20261120.md).

## Public precheck trước Batfish — nghiên cứu21/11

`bgp-public-necessary-v1` phát hiện thiếupeer và policy chặn toàn bộ LAN từ publicinput; không sửaIR, không cấmnonconnectedorigin. Sáu savedcandidate đều có lỗi public rõ, trong khi hai positive không bịbác. MộtA2diagnostic đã đổi14export attachments; Lab đãxácnhận H1/H3 thông nhưngròH2, BF vẫncoverageerror và2bất đồng. [Nguồn, giới hạn, delta và launcher mộtcandidate](../phases/bgp-plan-study-20261120.md#nghiên-cứu-khắc-phục-sau-pilot--public-necessary-precheck-2026-11-21).

Lab của probe đãxong: sửa exportnone giúp H1/H3 thông hai chiều nhưngleakH2. Lỗi cụthể nằmở R4 exportIR_p5/IR_p6 cho peers10.6.3.1/10.6.4.2 đangPERMIT; networkH3 tạiR2 vẫngây2bất đồng. [Before/after và evidence](../../results/bgp-public-precheck-20261121/lab-comparison.json). Không chạy lại launcher đãstarted hoặc gọi đó làfullpass.

## BGP02: hồi quy khi viết lại toàn IR — đã có workaround, 22/11

Scope instruction đơn thuần không ngăn model bật lại export trong lúc bỏ nonconnected origin. Proposal đó được giữ và bác, không ghép tay. Contract update theo device ID cho model tự chọn originate arrays; applier giữ các trường khác từ parent đã pass lab. Candidate cuối full grading PASS, 0 disagreement. Đây là workaround qua lựa chọn cfg được verifier hỗ trợ, không sửa semantics Batfish; reproducer/guard v5 và verdict cũ vẫn giữ. [Chuỗi/hash/demo](../phases/bgp-plan-study-20261120.md#đóng-chuỗi-sửa-kết-quả-cuối-và-phạm-vi-kết-luận). Không chạy lại launcher có run-started marker để tìm output khác.


### Object-controller dừng E trước khi sửa — mixed eligibility v2

Triệu chứng: syntax/scope pass, native lab fail, BF báo duy nhất
`bgp_origination_coverage`, agent dừng round0. Đây không tự động là BFoutage;
đọc từng report và evidence. Object-v1 dừngmọiE là nguyênnhân không córepair.
Policyv2 riêng chỉ cho sửa nativeFAIL có check/artifact corroborate, giữ E và
coverageguard; coverage-only/parser/outage vẫn dừng. Không xóa network hoặc
đổi verdict. [Đặc tả/lệnh/run riêng](../phases/bgp-plan-study-20261120.md#eligibility-mixed-coverage-v2--2026-11-22),
[tests/preflight](../../results/bgp-mixed-controller-20261122/readiness.json).
Offlineđãđạt; hiệuquảmodelv2 chờrootlab. Không chạy lại calibration đã hoàn tất.


Mixed-v2 đãquan sát: eligibility mởđượcrepair nhưng A1/A2 trảlại y nguyênplan.
Nếu thấy `environment_error stagnated`, đó là aggregateE kèm stopreason lặp,
không phải exception hoặc restorefail. Đã đối chiếu rawupdate/applier/parent,
messageskhác nhưng modeldecisionkhôngđổi. Nhánhđãđóngâm, khôngrerun launcher.
[Proof vàcost](../../results/bgp-mixed-controller-20261122/completed.json).


### Qwen2.5 7B: multi-system token mismatch và truncated object update

Triệu chứng countlocal6703/API6693 khi payload nhiều systemmessage. Pin template
OllamaQwen2.5 gom systemmessages qua `.System`, khác HFtemplate cũ. Dùng counter
version `qwen25-ollama-system-collation-v1`, kiểm model/templatehash và actualAPI;
không sửa token giả hoặc lẳnglặngbỏguard. Run mismatch giữ riêng, responseA1
đã audit lại khônggeneration mới. Chỉ hỗ trợ textchat, khôngtool/image.

Nếu output eval_count3072/done_reasonlength và JSONparsefail: giữraw, không
nốioutput/tríchpolicy/áp lênlab. Đây là outputbudget/schemafailure, không phải
lỗiFRRparser hoặc bằng chứng model chọn đúng mạng. Đối chứng7B hiện đãđóngâm;
khôngrerun để chọn đáp án. [Bằng chứng/chi phí](../../results/bgp-object-7b-paired-20261122/summary.json).


### Action JSON hợp lệ nhưng public ASN sai

Diagnostic bgp-actions-v1 output653token/13actions đãkhôngtruncated nhưng sửa
sai4publicfixedASNs. RawJSONvalid/renderedsyntaxPASS không đủđể nạplab:
protocolscopeFAIL, replayprepare từchối đúnggate. Giữraw/actions/config/errors;
không bỏset_asn khỏi output saukhi sinh hoặc chỉchọnpeerđãthêm để ghépparent.
[Evidence/địnhvị lỗi](../../results/bgp-actions-20261122/summary.json). Đợt đãđóng
max1call, khôngrerun. Guardinvariants và repairfeedback là phươngpháp mới cần
địnhtrước, không thayđổiverdictcũ.


### Guard sửa hết ASN nhưng transaction vẫn bị bác vì export

Public guard kiểm trên copy rồi bác toàn transaction, không tự sửa ASN hoặc
commit action tốt. Diagnostic22/11 giảm9→3publicerrors nhưng cả14exportbindings
vẫn none nên ba LAN required đều all_export_blocked. Continuation sinh action
khác format nhưng semantic candidate trùng; dừng stagnated. Đây không là lỗi
applier/FRR parser hoặc pass routing. Không nạp lab, không rerun để chọn kết quả.
[Evidence và giới hạn](../../results/bgp-action-guard-20261122/summary.json).


### Export vẫn none sau feedback binding cụ thể

Diagnostic `bgp-export-binding-witness-v1` đã nêu đủ14 binding theo thiếtbị/peer/
chiều/policy; model vẫn để14exportnone. Witness là IRtrace theo pinnedprofile,
không phải advertised-routes. Reproducer khôngmodel/lab:
`runs/batfish-venv/bin/python scripts/reproduce_bgp_export_block.py`.
Đã xácnhậnraw→actions→stagedplan→guardreport; không lỗi apply hoặc stalefeedback.
Giữ3all_export_blocked, bác toàntransaction. [Evidence](../../results/bgp-export-witness-20261122/summary.json).
Không rerun cùngnhánh hoặc gắn policy thaymodel đểép pass.


### Inline policy chọn permit nhưng materialization báo policies is too long

Compiler-v1 giới hạn8globalpolicies, nên rawJSONvalid không đồng nghĩa IR
materialization đạt. Không cắt policy hoặc sửa permit/deny. V2fold chỉuniform
rules bằng default, kiểm tương đương; V3nới64global/8per-router và emit policy
được dùng, validate cả policy không dùng. Controls/versions và re-evaluation
riêng được giữ tại [báo cáo](../phases/bgp-plan-study-20261120.md#inline-permitdeny-có-tiến-bộ-model-chờ-full-lab--2026-11-22).
Nếu peer nhầm IP link khác, dùng qualifiedpublicfeedback và literalfield-edit,
không tự điền IP. Candidate hiện guard/syntax/scopePASS nhưng BFcoverageE còn
predictedfailures; cần full lab qua `bash ops/run_bgp_inline_lab.sh`, chưa fullpass.
[Evidence](../../results/bgp-inline-policy-20261122/summary.json).


### BGP Established nhưng convergence timeout và H3 không lan

Nativeinline run22/11 có14sessionEstablished,FIBstable nhưng protocolreadyfalse:
5router thiếuH3. Đối chiếu p2 tạiR1←R6 vàp7 tạiR5←R6 đều deny192.168.3.0/24.
Đây khác với peeringchưalên hoặc FIBdaođộng. IRcut+nativeRIB/session làwitness,
không thay actualadvertised-routes. HaiBFdisagreementR2H2/traffic0 vẫn giữ.

Manualcontrols offline chứngminh import-only hếtH3fail nhưng còncoverage;
coverage-only hếtcoverage nhưng cònH3; bothBFpass. Không dùngcontrol thaymodel.
A2repair từnativefeedback vẫnexactno-op; không chạy lạilab cùngcandidate.
[Evidence/controls](../../results/bgp-inline-native-review-20261122/summary.json).


### Rule-edit sửa được import H3 nhưng aggregate vẫn environment_error

Ngày24/11 model tự đổi đúng hai ruleH3, cả5BFqueryH3pass. AggregateE còn do
R2network192.168.2.0/24 ngoàicoverage, cùngpredictedprefixH2/traffic0fail; không
phải ruleedit không cótácdụng. Chỉ thay peer-local rule, không mutate shared
policy cho các peer khác. Full lab mới còn pending; dùng
`bash ops/run_bgp_rule_lab.sh`, không chạy lại candidate22/11.
[Proof và giới hạn](../../results/bgp-rule-repair-20261124/summary.json).


### Rule lab pass nhưng tổng vẫn E

Ngày24/11 lab đãpass saumodelimport-ruleedit; H3 khôngcònlỗinative. BF vẫn
ngoàicoverage originationR2H2 và có2disagreement. Không chạylại lab cùngcandidate
hoặc đánhfullpass theo bên thuận lợi. Coverage-onlyadaptation riêng đãthử1call,
model trảnguyênoriginatearrays; không tựxóanetwork ởsnapshot/candidate đểép
đồngthuận. Rootadaptation chưaeligible(BFchưaPASS), không chạy launcher đó.
[Result/scope/cost](../../results/bgp-rule-native-pass-20261124/summary.json).


## 2026-11-24 — tiếp tục tự động qua điểm dừng đã review

Hiện15/72trajectory:9pass,4fail,2E. Static02 A2 repeat1 không chỉ là coverage:
lab không nhận probe H3→H1 trong khi BF dự đoán reachable. Cả3config giống
byte-exact repeat0. Giữ cả2E,không chọn kết quả thuận lợi.
Thêm supervisor vận hành riêng,không sửa runner/grader/feedback đã freeze:
`bash ops/continue_dev_hybrid.sh`. Chỉ tự tiếp tục khi điểm dừng mới đúng
Static02 A2 và hash config đã review; lỗi khác,restore fail,inflight hoặc
STOP đều dừng. Không retry/rescore/sinh lại lượt terminal. Mỗi phiên tổng
tối đa312call mới, tối đa72lần gọi runner con, có journal riêng. Dừng/status
vẫn dùng `bash ops/run_dev_hybrid.sh stop` và `status`. Supervisor đã kiểm
bằng artifact thật và hash/task âm tính; chưa chạy lab supervisor tại đây.
[Receipt](../../results/dev-hybrid-supervisor-20261124/summary.json).


## 2026-11-24 — OSPF01 initial thiếu interface/address

19/72trajectory:9pass/6fail/4E. Raw config chỉ có OSPF/cost,không có ip
address; native CLI chỉ thấy IPv4 loopback, không có adjacency. Batfish E do
parse warnings eth3 referenced before definition. Giữ E,không ghép base vào
raw output,không đổi prompt/grader đã freeze. Supervisorv2 cho phép tiếp
qua đúng hash OSPF01 đã review; unknown hash/disagreement vẫn dừng.4real
artifact gatechecks đạt; chưa chạy thêm model/lab tại bước review. Receipt:
`results/dev-hybrid-ospf-stop-20261124/summary.json`. Tiếp tục cùng lệnh
`bash ops/continue_dev_hybrid.sh`; lượt terminal không sinh lại.


## 2026-11-24 — supervisorv3: nhận diện lớp lỗi OSPF đã review

20/72trajectory:9P/6F/5E. A1 OSPF01 cùng lỗi thiếu địa chỉ/eth3 warning nhưng
hash khác B1, nên whitelist hashv2 dừng. V3 kiểm hash artifact còn nguyên,
3router thiếu ip address, đúng4tool statuses,không disagreement,đúng2env
properties với mọi warning row chỉ eth3 undefined và evidence tồn tại.
4artifact-based tests đạt,bao gồm từ chối warning khác/hash sai/disagreement.
Giữ nguyên runner/grader/feedback/verdict đã freeze; chỉ vận hành tiếp ca độc
lập. Không retry/rescore hoặc cấp thêm vòng sửa cho trajectory E đã terminal.
Receipt:`results/dev-hybrid-supervisor-v3-20261124/summary.json`. Lệnh tiếp:
`bash ops/continue_dev_hybrid.sh`. Không đảm bảo lỗi mới khác lớp sẽ tự đi qua.


## 2026-11-24 — 46/72: đo được tự sửa OSPF02

15P/9F/22E;6repaired pass trên1ca OSPF02×3repeat×2agent, không phải6ca độc lập.
B1 cả3fail output contract(router-id);A1 literal FAIL sau2repair đạt fullpass,
A2 sau1repair đạt fullpass. Đã audit6finalresults,không disagreement. BGP01
A2 cả3terminal context_overflow_before_call: prompt12070+reserve3072+margin64
vượt12288,nên0repair thực sinh;không coi model đã thử sửa rồi thất bại.
BGP02 có native export/policy H2fail và BF origination coverage/disagreements.
Giữ nguyên E. Supervisorv4 chỉ thêm đúng hash fullconfig BGP02 đã review,
đúng5tool statuses và BF coverage env duy nhất; khác config/lỗi vẫn dừng.
4supervisor tests và artifact BGP02 check đạt,freezehash còn nguyên. Restore
pass. Receipt:`results/dev-hybrid-46-review-20261124/summary.json`.
Tiếp tục phần chưa chạy:`bash ops/continue_dev_hybrid.sh`.
Không đổi feedback/context/grader giữa campaign; tối ưu feedback phải sang
phiên bản dev mới, không cứu vòng chưa sinh hoặc ghi đè số liệu hiện tại.


## 2026-11-24 — supervisorv5: BGP02 tên policy khác, quyết định giống

48/72trajectory:15P/9F/24E. A2 đổi policy-1 thành bgp-policy-1 nên bytehash
FRR khác, nhưng semantic IR digest bằng B1/A1 đã review. Gate mới yêu cầu
semantic digest cố định và FRR lưu phải bằng exact pinned render(IR,public
base),cộng điều kiện5tool/BF coverage trước. Không sửa fileconfig/verdict.
7tests đạt:3artifact BGP02 nhận diện; ASN đổi/renderer mismatch bị từ chối;
unknown warning/disagreement OSPF bị từ chối. Frozen hashes còn nguyên.
Receipt:`results/dev-hybrid-supervisor-semantic-20261124/summary.json`.
Tiếp tục:`bash ops/continue_dev_hybrid.sh`. Không sinh lại trajectory terminal.


## 2026-11-24 — đối chứng hybrid dev hoàn tất72/72

Đã audit117candidate calls,224427input/79426outputtoken,10695.649s API
(~178.3phút cộng thời gianAPI; không phải walltime campaign, không gồm tool).

| Method | Pass/24 | Fail | Environment error | Repaired pass |
|---|---:|---:|---:|---:|
| B1 |3|12|9|0|
| A1 |9|6|9|6|
| A2 |9|3|12|6|
| Tổng |21/72|21|30|12|

OSPF02: B1fail cả3repeat, A1sau2repair vàA2sau1repair fullpass cả3repeat.
Path02: B1fail cả3repeat,A1/A2sau1repair fullpass cả3repeat.12repair successes
thuộc2ca,không12ca độc lập. Initial+settings khớp từngca;A1literalFAIL đã
audit. Mọi fullpass có tất cả toolpass,không disagreement; evidence đầy đủ.

Static02: cú pháp sai, A1lặp,A2đếnECMPcoverage/disagreement. OSPF01: thiếu
IPinterface và cảnh báo parser đã review, giữE. Path01:A1lặp cú pháp;A2sửa
được cú pháp nhưng H2path/reachability vẫnfail rồilặp. BGP cả18trajectoryE;
BGP01A2 chỉinitial,3repaircall bị chặncontext12070+3072+64>12288. BGP02
cóexport H2fail cùngcoverage/disagreement,không đủ điều kiệnrepair của phiên
bản đãfreeze. Không xem E nhưpass/fail,không nội suy vòng chưa sinh.

Freeze/source/calibration hashes nguyênvẹn,restorepass,khônginflight/lock.
Campaign đã đóng,không chạyresume hoặc supervisor nữa. Primary288/216/B0
giữnguyên. Đây là composite7B dev,không thay score chính thức hay chứng minh
cải thiện BGP. CI theo ca có tối đa2ca/nhóm và bỏcặpE;không tổngquát hóa từ
3repeat deterministic. Reporter regression/breakage riêng vẫn cần hoàn thiện.

Receipt:`results/dev-hybrid-completed-20261124/summary.json`. Phiên bản tiếp
theo phải táchrun/method: thu gọn feedback theo token thực, phân biệt parser
warning do config với hạ tầng bằng calibration, giữ trường interface public
trong outputcontract thống nhất. Chưa đổi bất cứ phương pháp/grader nào ở
bước nghiệm thu này;không tự sinh lại trajectory đã xem.


## 2026-11-24 — feedback gọn và controls parser sau campaign

Không đổi campaign72/72, primary288/216/B0 hoặc grader. Triển khai opt-in
`compact-observed-feedback-v2`: chỉ gửi current IR một lần, bỏ raw-output
trùng lặp; tối đa3finding gốc, giới hạn observation có nhãn thu gọn, không
gửi lại topology/evidence paths trong mỗi lỗi. A1literalFAIL,B1khôngfeedback.
Schema repair/model7B/digest/options giữ như phiên bản trước.3unit tests đạt.

| Ca | Input mới | Context12288, reserve3072+64 | Một call mới |
|---|---:|---|---|
| BGP01 |5314 (cũ12070)|Đủ budget|JSONschema đạt; duplicate originated prefix|
| BGP02 |4890|Đủ budget|JSONschema đạt; duplicate originated prefix|

Hai call thực5314/495 và4890/123input/output token;91.590s và26.875s API.
Model chọn add_origin_prefix cho prefix đã tồn tại trong parent. Validator
từ chối nguyên transaction, không tự bỏ action hoặc chuyển add thành remove.
Vì vậy khâu context đã xử lý được, nhưng chưa tạo candidate hợp lệ hoặc
fullpass mới. Không replay lab cho invalid transaction. Cần phân biệt rõ
unsupported origin đang tồn tại với missing prefix trong feedback kế tiếp;
không xem wording này là đã được model chứng minh hiệu quả.

Bốn controls offline,khôngLLM/không native topology mutation,đềuFRR parser
vàdaemon-load pass. Chỉ thay thứ tự block,giữ multiset câu lệnh:

| Control | Batfish | Parser finding |
|---|---|---:|
| Model original,thiếuIP |environment_error|2|
| Model interfaces first,vẫnthiếuIP |fail|0|
| Reference original |pass|0|
| Reference router first |environment_error|2|

Kết quả chứng minh tính nhạy thứ tự của pinned Batfish parser trong4control;
không chứng minh native routing tương đương phổ quát. Hết warning không làm
model config đúng, vì IP vẫn thiếu. Chưa đổi classification/grader; adapter
hoặc chuẩn hoá mới phải version riêng và calibration trước khi dùng.

Code:`src/a1_intent_routing/compact_feedback.py`,
`ops/probe_compact_feedback.py`,`ops/check_ospf_parser_order.py`.
Artifact:`runs/compact-feedback-dev-20261124-01`,
`runs/ospf-parser-order-controls-20261124-01`. Không chạy lại các run này.
Receipt:`results/compact-feedback-and-parser-controls-20261124/summary.json`.
Staging7path cũ được giữ;khôngcommit/push. Không cần lệnh sudo ở bước này
vì chưa có candidate mới đủ điều kiện full-lab. Chưa sẵn sàng nộp.


## 2026-11-24 — feedback v3 và projection khai báo interface

Phiên bản thử nghiệm mới, giữ nguyên toàn bộ primary, campaign72/72 và grader
mặc định. Feedback ghi rõ các prefix coverage **đang tồn tại**, không phải
prefix thiếu; lỗi sender export gắn đúng router/peer/policy dựa trên binding
trong current IR. Không suy ra quyết định permit/deny hoặc di chuyển origin
cho model. A1 vẫn chỉ nhận FAIL. Sáu test đạt. Hai call7B/settings cũ được
định trước, không gọi lại diagnostic v2 đã thất bại.

| Diagnostic | Input/output token | API giây | Kết quả thực tế |
|---|---|---:|---|
| BGP01 |5596/464|82.489|IR hợp lệ; thay đổi quyết định; syntax/scope/Batfish pass; chưa native lab|
| BGP02 |5120/199|33.035|IR hợp lệ; sửa3export binding; syntax/scope pass; Batfish còn coverage E và lỗi routing|

BGP01: model chọn15remove_origin_prefix, giữ H1 ởR1,H2 ởR4,H3 ởR6, transit
không originate LAN không nối trực tiếp. Client chỉ áp đúng raw action list,
không bỏ statement thay model. Không còn duplicate-prefix ở hai diagnostic.
BGP02: model đặt policy deny H2/defaultdeny cho3peer, còn khả năng chặn cả
traffic cần permit và chưa xử lý origination coverage. Không tuyên bố đã sửa
xong BGP02 hoặc fullpass mới. Raw/IR/config/payload đều giữ riêng.

Projection opt-in `frr-ospf-forward-interface-declarations-v1` chỉ thêm stub
`interface NAME`/`exit` ở đầu cho passive-interface được tham chiếu trước
**chính khai báo interface có sẵn ở phần sau candidate**. Không lấy tên/địa
chỉ từ topology/oracle, không thêm IP, không đổi policy hay thứ tự câu lệnh
gốc. Mỗi config có provenance. Interface chưa từng khai báo không được suy ra.

Calibration offline5/5: model gốc/projected vẫn fail routing do thiếuIP, hai
reference sau projection pass, undefined eth9 vẫn environment_error. Cả5
đều qua FRR parser/daemon-load. Đây chưa phải chứng minh native routing tương
đương, chưa thay snapshot adapter hoặc verdict cũ.

Đã chuẩn bị replay native6entry:4control trước/sau projection (model/reference)
và cả2candidate model hợp lệ. Plan kiểm raw response→wire→IR→rendered FRR
byte-exact, source/config hashes; giữ negative results. Kiểm chứng yêu cầu
sudo mật khẩu nên chưa chạy tại bước này:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_projection_diagnostics.sh
```

Lệnh không gọi model; có health/log/result/state/restore. Control sai hoặc
candidate gặp environment/disagreement chưa đạt đều dừng. Entry đã hoàn tất
không chạy lại. Stop/status:

```bash
bash ops/run_projection_diagnostics.sh stop
bash ops/run_projection_diagnostics.sh status
# Sau dừng sạch (không inflight, restore pass, tiến trình đã thoát):
bash ops/run_projection_diagnostics.sh resume
```

Mất điện giữa entry giữ inflight để audit, không tự retry hoặc xóa marker.
Nếu control chưa đạt, review trước khi resume. Restore trong state này là
của replay mới; không dùng state campaign cũ để suy an toàn tắt máy.

Evidence:`results/feedback-v3-projection-20261124/summary.json`; raw runs:
`runs/compact-feedback-v3-dev-20261124-01`,
`runs/ospf-interface-projection-controls-20261124-01`,
`runs/feedback-projection-native-20261124-01`. Native replay hiện0/6; chưa có
fullpass mới, chưa chọn/freeze phương pháp cho72trial khác hoặc eval.


## 2026-11-24 — native replay hoàn tất: BGP01 full verified pass

Đã audit đủ6entry,4control đúng expected,422evidence artifacts tồn tại/hash
đã lưu. Restore pass,không inflight. Grader mặc định và campaign72/primary
giữ nguyên.

| Entry | Syntax/scope | Native | Batfish | Kết luận |
|---|---|---|---|---|
| Model OSPF source |pass|fail|E|Control đúng|
| Model OSPF projected |pass|fail|fail|Không cứu cấu hình thiếuIP|
| Reference router-first source |pass|pass|E|Control đúng|
| Reference router-first projected |pass|pass|pass|Native giữ nguyên; parser được xử lý|
| BGP01 v3 model |pass|pass|pass|Full verified pass,0disagreement|
| BGP02 v3 model |pass|fail|E|Còn policy/coverage; giữ nguyên E|

Hai cặp OSPF trước/sau có vector trạng thái native checks và địa chỉ interface
giống nhau. Đây là kiểm chứng trong controls đã chọn, chưa chứng minh phổ
quát mọi cú pháp hoặc cho phép đổi snapshot adapter mặc định. Undefined
interface vẫn giữ E ở calibration offline.

BGP01: toàn bộ required assertions pass,không errors/disagreements. Tool
sender-export pass ở nhánh not-applicable vì ca này không yêu cầu deny-export;
không khai đã đo export filtering cho ca này. Đây là coverage adaptation:
parent đã native pass nhưng Batfish E; model tự chọn15remove_origin_prefix
để chuyển sang representation được mô hình hóa, giữ LAN announcements tại
các router nối trực tiếp. Không xem parent là sai FRR và không cộng diagnostic
vào score72. Có đầy đủ raw→wire→IR→config provenance.

BGP02 mới chỉ sửa3peer export binding, còn leak H2 tại R3/R4/R5/R6; policy
đã sửa có defaultdeny nên có thể chặn cảprefix khác. BF còn nonconnected
origination coverage và nhiều bất đồng với lab. Chưa full pass. Bước tiếp:
feedback gộp đủ các peer còn lỗi, phân biệt deny H2 với việc giữ traffic cần
permit, rồi đo thêm trong run/version riêng; không đổi verdict cũ.

[Proof](../../results/projection-native-completed-20261124/summary.json)
(đường dẫn tính từ docs/phases; xem cùng file tại results/ khi đọc mục khác).
Replay `runs/feedback-projection-native-20261124-01` đã6/6,không cần chạy lại.
Chưa chọn/freeze phương pháp mới cho8dev hoặc mở rộng sang eval.


## 2026-11-24 — BGP02: đợt v4–v6 đã chạy, chưa đạt

Đã thực thi3call7B local có giới hạn, settings/digest/context12288 và output
3072 giữ nguyên. Input từngcall7028/6344/6977token đều preflight đạt và token
API khớp. Tổng20349input/1457outputtoken,305.269giâyAPI; không có retry ẩn.

| Run | Feedback thực tế | Kết quả |
|---|---|---|
| grouped-feedback v4 |Đủ11peer lỗi,14binding đã đo và15origin statements|IRmaterialize/syntax/scope đạt; mọi export policy thành deny; BFvẫnE|
| policy-cut v5 |28testRoutePolicies đo trên candidate v4|Model addprefix đã có,validator từ chối nguyên transaction|
| rejected-transaction v6 |Rawtransaction v5+lỗi duplicate+13precondition observations|Model vẫn addprefix đã có; validator từ chối|

Probe dùng đúng Export_Policy từ bgpPeerConfiguration,chiềuOUT,routeH1/H3:
28/28DENY. Không lấy RIB nhận vắng mặt làm bằng chứng export. Đây là phép đo
policy trên route đầu vào,không thay native advertised-routes/full reachability.
Public guard hiện có xác nhận v4 all_export_blocked cho H1/H3; BGP01fullpass
candidate vẫn guardpass. Lỗi v4 vì thế không chỉ là coverage Batfish.

Bốn unit tests mới đạt(grouped feedback2,policycut2). V6tái hiện đúng lỗi
validator trên cùng validparent; toàn bộ transaction bị rollback, không tự
bỏ action hoặc đổi add→remove. Lượt invalid không có config mới đủ điều kiện
replay. Đợt kết thúc sau3call như đã chốt,không mở thêm nhánh sinh.

Không yêu cầu sudo ở bước này. Hai launcher native nháp chưa dùng đã rà
tham chiếu rồi đưa vào archive cục bộ:
`runs/bgp02-bounded-remediation-20261124/unused-launchers`. Không xóa hồ sơ
gốc hoặc thay input để lấy pass. BGP01v3fullpass và4projection native controls
đã nghiệm thu giữ nguyên; campaign72,primary288/216,B0 không đổi.

Receipt:`results/bgp02-bounded-remediation-20261124/summary.json`;
handoff tối thiểu:`results/bgp02-bounded-remediation-20261124/handoff.json`.
Handoff có payload/raw/IR/version/options và observed/expected,không yêu cầu
lặp lại controls đã đóng. BGP02phương pháp hiện tại vẫn chưa đạt; chưa chọn
phương pháp mới hoặc cập nhật điểm chính thức.


## 2026-11-25 — BGP02: sửa một policy bằng4B, đang chờ native

Đã triển khai hai codec opt-in: bảng policy/originate đầy đủ và thay một
policy object theo ID. Renderer không tự chọn default, prefix hoặc permit/deny.
ASNs, peers, activation, bindings giữ từ parent model đã kiểm chứng; không
lấy reference/oracle làm base. Đây là sửa theo giai đoạn trên parent có
peering hợp lệ, chưa phải phương pháp sinh mới toàn bộ mạng.

Đã chạy sáu call, ghi riêng mọi kết quả âm:

| Diagnostic | Kết quả |
|---|---|
|7B bảng đầy đủ +feedback cũ|Sao chép quyết định sai; không đổi ngữ nghĩa|
|7B fresh intent Việt|Originate cả3LAN trên mọirouter, exportpermitH2; BFcoverageE|
|7B fresh public-spec|Cùng ngữ nghĩa sai với bản Việt; không gộp thành tiếngAnh|
|4B fresh, cùng payload/schema/settings với7B ngoài model|Chọn connectedorigins đúng; exportdefaultdeny làm H1/H3fail|
|4B sửa bảng bằng publicguard|No-op; giữ fail|
|4B sửa một policy với vị trí lỗi+2mapped policyqueries|Model đổi đúng một policy; syntax/scope/Batfish pass46/46|

Hai phép đo OUT policy hiện tại choH1/H3 đềuDENY. IRtrace định vị chúng rơi
vào default của policy dùng bởi14exportbindings; trace chỉ giải thích trong
tập con, không thay native hoặc Batfish. Model trả object mới với permitH1,
permitH3,denyH2,defaultpermit. Client áp nguyên object; mọi device/peer/origin
object giữ byte-value bằng parent. Payload/model/digest/token/time đã lưu.
Sáu call không phải một benchmarkA2 đãfreeze; outputcontract thay giữa các
giai đoạn, nên không quy hiệu quả chỉ cho feedback hoặc kết luận4B tốt hơn7B
tổng quát. Có3codec tests,2fresh-input tests,2single-policy tests đạt.

Native plan đã khóa hai candidate: initial4B fail và localizedrepair offline
pass. Intermediate no-op có renderedFRR byte-identical initial, được giữ
trong lineage/tokencost nhưng không replay cùng config hai lần. Đã đối chiếu
raw→wire→IR→FRR byte-exact cảhai. Không chọn kết quả tốt nhất để thay score.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_one_policy_4b_lab.sh
```

Lệnh0generation, cần Terminal sudo; chạy đủ fullgrader gồm sender-export và
restore. Initial fail là kết quả dự kiến, repair chưa được gọi fullpass trước
khi đo native. Có log/checkpoint; environment/disagreement mới dừng.

```bash
bash ops/run_one_policy_4b_lab.sh stop
bash ops/run_one_policy_4b_lab.sh status
# Chỉ resume sau dừng sạch, restore pass và không inflight:
bash ops/run_one_policy_4b_lab.sh resume
```

Mất điện giữ inflight để audit, không tự sinh/replay lại. Native hiện0/2.
Campaign72/primary/B0 và grader vẫn nguyên.
Receipt:`results/bgp02-policy-object-progress-20261125/summary.json`; native
plan:`runs/bgp02-one-policy-native-20261125-01/plan.json`. Không chạy lại
các diagnostic đã cósummary. Chưa chọn/freeze phương pháp cho eval.


## 2026-11-25 — BGP02 4B: initial fail → localized repair full pass

Đã nghiệm thu native replay2/2. Initial fail cả lab và Batfish (export H2 đã
đạt nhưng chặn cả H1/H3). Sau model thay một policy, tất cả5tool pass:
syntax18checks, scope20, native68, Batfish46, sender-export29 =181/181.
Không có error/disagreement; restore pass,không inflight. Đã audit260đường
dẫn evidence và lưu hash cùng raw-model lineage.

H2 vẫn có tại origin R4 (tránh kiểm tra vắng mặt rỗng), không được quảng bá
trên14/14chiều eBGP. Hai assertion policy OUT tại origin đềuDENY;12policy
probe ở non-origin chỉ là diagnostic,không khai chúng thành assertion cấm
export bắt buộc. Đây là bằng chứng sender-side,không dựa riêng vào RIB nhận.

Model tự trả policy mới: permitH1/H3,denyH2,defaultpermit. Client áp nguyên
object có ID do model chọn; device/peer/originate giữ nguyên. Validparent4B
đã chọn đúng connectedorigins. Chuỗi4B có3call thực:initial,full-table no-op,
localized-policy repair. No-op được giữ trong token/time; không được giấu hoặc
chấm lại thành pass. Source/raw→wire→IR→FRR đã kiểm byte-exact. Năm module
grader cốt lõi giữ nguyên hash so với proof lịch sử.

**Giới hạn:** một ca dev sửa theo giai đoạn; đổi outputcontract trước bước
localized repair. Không phải một quỹ đạo A2 của phương pháp đã freeze và
không thay score72/primary/B0. Peering/binding đầu vào từ parent model đã
kiểm chứng, không phải oracle/reference; chưa chứng minh sinh toàn mạng mới
hoặc model4B tốt hơn7B tổng quát.

Proof:`results/bgp02-4b-native-fullpass-20261125/proof.json`. Có thể xem lại
evidence mà không gọi model/lab:

```bash
python3 scripts/demo_bgp02_policy_repair.py --policy
```

Lệnh đã chạy kiểm chứng thành công. Cần raw artifacts local; source-only clone
không đủ. Đây là artifact replay,không thay fresh-host reproduction hay demo
live/video. Rootreplay `runs/bgp02-one-policy-native-20261125-01` đã hoàn tất,
không cần chạy lại. BGP01v3 vàBGP02staged4B đều đã có fullpass native riêng.
Phần còn lại là controller chung/version chốt,đối chứng dev đủ phạm vi và bộ
sản phẩm nộp; không tự đặt điều kiện mọi model/BGPcase phải pass.

## Dừng khẩn cấp inline v4 — 2026-12-05

STOP là dừng ở biên candidate; HTTP call nonstream đang dở không bị hủy
bởi fileSTOP hoặc SIGTERM(handler chỉ ghiSTOP). Không hứa stop tức thì.
Có launcher riêng `ops/emergency_stop_inline_v4.py`:sudo --abort xác minh
freeze và exactworker trong repo,giữ snapshot state trước khi SIGKILL đúng
worker,giành lablock rồi restore. Không xóa inflight/không retry generation.
Chạy `sudo runs/batfish-venv/bin/python ops/emergency_stop_inline_v4.py --abort`.
Chỉ shutdown khi output `lab_safe_to_shutdown: true`. Cờ này xác nhận
runner/lock/restore;không khẳng định campaign hoàn chỉnh. Ordinary status
có thể vẫn safe_to_power_off=false vì inflight được giữ để audit. Resume
sau ngắt khẩn cấp phải audit vòngdở,không xóa marker để sinh lại.
Script đã py_compile/check read-only;chưa thực thi abort thật do sudo cần
mật khẩu. --check bằngsudo đọc được /proc rootworker đầy đủ hơn user thường.

## Kiểm soát chất lượng trước thí nghiệm tiếp — 2026-12-05

Đã thêm audit độc lập `scripts/audit_unified_run.py`:kiểm hashmessages/options,
roundbudget,B1onecall,A1literalFAIL,initialparity,candidateidentity và
provenanceverdictcache;pass phải có đủ5mandatoryreports. Auditv4integritypass,
không đổi verdict;không đồng nghĩa xác nhận semantic correctness toàngrader.
Evidence:`results/unified-inline-v4-completed-20261205/integrity-audit.json`.

Phát hiện rủi ro A2BGP01round2:latestoutput trước đó invalid nhưng assistant
được dựng từ older validIR,feedbacklại thuộc invalidoutput. Module mới
`repair_evidence.py` giữ nguyên rawattempt mới nhất cho cảA1/A2,không silently
fallback. A2 không định vị lỗivalidator bằng olderIR;thiếuoriginate ưu tiên
trước lỗiroute/policy dây chuyền. Overflow phải dừng trướccall.

9test mới(6context,3audit) +12inline regression đạt.26payload từ13output
thật đều vừa context(maxprompt8121,reserve4096,margin64);payload mới có thể
vượtbudget và khi đó phải dừng,không dùng kết quảfit này như bảo đảm mọicall.
Evidence:`results/quality-audit-unified-20261205/summary.json`.0generation,
không sửa stageduserfiles/oldfrozenruns. Module mới đãtest,chưa ghép vào
runnerfreeze mới;không yêu cầu chạy lại campaignv4. Chưa kết luận hiệuquả
model được cải thiện và chưa mở7Bcampaign.

## Tích hợp hoàn chỉnh context và streaming — 2026-12-05

Đã tích hợp latest-attempt context vào runner riêngv5;kiểm resume/parity/cache/
lock toànluồng,initialpublic-only vàkhông đổi so v4. DiagnosticA2BGP02 thật
đúng1call từmodelparent đã chạy nhưng hết900giây trước response hoàn chỉnh;
giữ environment_error,không retry,tokenAPI unavailable=null. Log dịch vụ
xác nhậncancel vàallslotsidle. Không ghi thành candidatefail/modelineffective.
Nguồn:`runs/evidence-aligned-one-repair-20261205-01/summary.json`.

Để sửa tầngvận hành,đã tích hợp streaming vào runner v6,không sửa nguồn đã
freezev4/v5. Ghiactualtransportrequest,NDJSONchunks vàprogress trong khi sinh.
Không coi chunkcount làtokencount. Chỉ finalAPImetadata mới cung cấp token.
STOP kiểm sau mỗi chunk;đóngresponse khi ngắt,giữpartial vàEterminal,restore
lab;resume tiếptrajectorykhác,không retry vòng đãngắt. Vì vậy cancel có thể
thay đổi completeness/chi phí trajectory;không coi như quỹđạo không bị ngắt.
IdleHTTPtimeout60giây,totaldeadline1800giây phù hợp hơn max4096tokens ở
~3token/s;đây làdeltaorchestration công bố,không thaymodel/options.

45tests đạt;smokeNDJSON thật1call/1outputtoken đạt(transportonly,không có
định tuyến/candidate/score).8nativecontrols táidùng đúnghash(codec/grader
không đổi),v6freezeđạt. Không đòi chạy lạicalibration hoặcprimary.
Evidence:`results/evidence-aligned-integration-20261205/summary.json`.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_inline_v6.sh run
```

Sudo lab cần mật khẩuTerminal. Launcher sẵn chạy trọn6trajectory,max26call;
không cần chia2call/batch. Chưa chạy campaignv6;chưa có cải thiện model được
đo. Không chạy lại v4/v5/diagnostic1call. Dừng bằng
`bash ops/run_unified_dev_inline_v6.sh stop`. Xem gọn:

```bash
runs/batfish-venv/bin/python ops/unified_status.py runs/unified-dev-inline-v6-20261205-01
```

Chờsafe_to_power_off=true sau restore;resume bằnglauncher v6. Nếu lỗi giữa
đoạn ghi state/restore vẫn giữinflight vàphải audit,không xóa marker.

## V6 review và sửa object có đối chứng — 2026-12-06

V6 hoàn tất6/6:5fail/1E,11call,9materialization,2lengthcutoff. Restorepass,
khônginflight,hash/verdict integritypass. BGP02A2 đã qua import necessaryguard
nhưng xuất hiện H2advertised=True trong native sender evidence;lab thiếu
route/reachability. BFv5 E vì networkkhôngexactconnected,không phải dịch vụ
mấtkết nối. Giữ cả E,disagreement và các lỗi lab/export;không đổi thànhpass.
Evidence:`results/unified-inline-v6-completed-20261206/summary.json`.

Audit context mới đối chiếu actualassistant text:không có olderIRfallback
ở v6. Cảnh báo heuristic cũ là falsepositive,được giữ hồ sơ nhưng giải quyết
bằng `actual-context-audit.json`;11actualtransportpayload khớp payload đã
lưu ngoài streamflag được công bố. Không sửa grader để làm đẹp số liệu.

Đã chạy hai diagnostic riêng,1call/model,từ cùng candidatev6 đã có native
errors. Cùngmessages/schema/options1536outputtoken,chỉ khácmodel;Qwen3 4B
vàQwen2.5 7B khácfamily nên không cô lập ảnh hưởng parametercount. Dùng
bộđếm templateđúngcho7B;digest pin/modelloaded/APIpromptcount kiểm đúng.
Không tải model mới.4B785outputtoken/~150giây:chọn duplicate set_originate,
lastwrite thay listtrước,dẫn tới mấtH2;syntaxP/guardF.7B548token/~120giây:
chọnexportpolicy/defaultdeny,routing chưa đạt;syntax/scope/guardP,BFE còn
coverage+routefailure. Không candidate nào đủgate offline để chuẩn bịnative
replay;không có fullpass mới,không mở thêmcampaign/LLMcall.

Cả2diagnostic không làA2standardtrajectory,không đổ vào score6hayprimary.
7Bprepare-01 lỗi thiếuVERSION trướccall(0generation),giữ tại chỗ và thay
bằng-02 sau bổ sungcontracttest;không overwrite.
Evidence:`results/observed-object-repair-pair-20261206/summary.json`.

Đã triển khai codec opt-in`bgp-inline-policy-actions-v2-atomic`:mộttrường
chỉ được thay một lần/transaction;wholepeer vàsubfield khôngghi chồng.
`set_originate` là list thay thế đầy đủ,khôngappend. Rejectduplicate cópath,
không tựunion/dedup hoặc cứu quyết định sai.6tests riêng vàcounterexample
4B thật được reject tại$.actions.5(đổi versionchỉ cho control,không sửaverdict
cũ).63regressiontests đạt. Codec mới chưa có hiệu quả model/native calibration
riêng,chưa ghép vào runv6 frozen;không tuyên bố đã sửa được routing.
Handoff tối thiểu:`results/observed-object-repair-pair-20261206/handoff.json`.
Bước tiếp phải thiết kế repairtransaction rõ semantics vàđánhgiá tác động
trên dev trước freeze;không tăngprompt/campaign vôhạn hoặc mở eval lúc này.


`context_blocked` kèm `Cannot invent an unattached policy`: ở fresh v2 đây là lỗi chuyển global IR sang inline view, không chứng minh overflow. Không thay sentinel bằng policy tự chọn. Adapter/continuation đã kiểm offline: [review](../phases/bgp-plan-study-20261120.md), `ops/run_fresh_bgp_global_continuation.sh`; giữ run v2 gốc.


BGP export sửa nhưng connectivity vẫn fail: đối chiếu payload có bị toàn lỗi export chiếm giới hạn8findings không; kiểm peerState Policy, import binding none, originate coverage và shared-policy references. Không xem advertised-routes rỗng là policy DENY. Xem [root-family/global diagnostic](../phases/bgp-plan-study-20261120.md) và `results/bgp-root-feedback-20261207/readiness.json`.


Missing import policy đã có đối chứng native BGP02: chỉ mở IN14peer làm13nativefail→pass, có4chiều same-prefix-sent/accepted-only-B. [Evidence A/B](../../results/bgp-import-ab-20261207/summary.json). Collector neighbor-detail command cũ unsupported trênFRRpin; giữraw và dùng [audit route theo peer](../../results/bgp-import-ab-20261207/completed.json),khôngcoiJSONrỗnglàpass. Không suyfullBatfish/modelrepair từB chẩnđoán.


Public precheck pass không chứng minh export intent: post-AB candidate FRRpass nhưng14mappedBFOUTPERMIT thayDENY. [Evidence](../../results/bgp-ab-evidence-repair-20261207/completed.json). Đếm changedfields thực;set_originate lặpgiátrịkhôngphảisửacoverage.


Patch thiếu nghĩa vụ: [ledger trước deploy](../../results/bgp-obligation-study-20261207/completed.json) kiểm physicalpeer+direction,shared-policybindings,coverage vànecessaryH1/H3transfer;giữgraderđộc lập. IN tạiR1peerR6 làroute R6→R1. No-op chỉghichúkhicònnghĩavụliênquan;proposal mới13exportactions vẫnpermit,atomicđãchặntrướclab.


Complete JSON vẫn có thể sai mạng: [decision-table diagnostic](../../results/bgp-decision-table-study-20261207/completed.json) đủmọikey nhưngINdenyH1H3/OUTpermitH2. Wire+token+literalcodec28directionđãaudit;khônggánlỗiđảoIN/OUTchocodekhichưacóbằngchứng. Ledgerchặnlab,khôngtínhbindingpresentlàroutingpass.


Publicsourceavailability≠remoteexportpermission: [stagedmodelproof](../../results/bgp-staged-model-20261207/readiness.json) đạtFRR/BFoffline sau typedpredicate+modelsourcechoice. Khiorigscopeđổi, OUTproperty cóthểđổi export_policy→policy_probe; [witnessbridgecalibration](../../runs/bgp-model-full-lab-20261207-01/offline-witness-calibration/summary.json) giữrawgradevàactualmappedaction,khôngwaiveEhoặcbiếnPERMITthànhDENY. Native chưađượcclaimtừofflinepass.


BGP02 đã có [model-staged full native proof](../../results/bgp-staged-model-20261207/completed.json):sourcechoiceđúng/14OUTDENY/68native+46BFchecksP,guardaccept29progress,restoreP. Giữscope seen-devdiagnostic,sơđồmớiđangcầnfreeze/8devcomparison;khôngrerun cácnegativecampaignhoặcproofđểchọnbest-of.


### Fresh-choice: dừng, root-owned state và mất điện

Dùng `bash ops/run_fresh_choice_dev.sh status` để đọc state, không ghi đè
summary của runner đang hoạt động. `stop` hủy stream nếu còn đang sinh; call
đã bắt đầu giữ E và vẫn tính ngân sách. Chờ restore và `safe_to_power_off: true`;
không xóa lock/state để ép tiếp tục. Nếu còn inflight sau mở máy, chạy
`bash ops/run_fresh_choice_dev.sh recover` rồi `resume`: lượt dở được giữ E,
parent không đổi và không được gọi lại ngầm. Health/tool/coverage E giữ riêng,
không coi là model sai cú pháp. Kiểm hash lỗi thì dừng, không sửa manifest cũ.
[Kiểm chứng và lệnh đầy đủ](../phases/bgp-plan-study-20261120.md) ·
[receipt](../../results/fresh-choice-dev-20261207/controller-readiness.json).
