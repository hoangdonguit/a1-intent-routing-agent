# Đợt BGP giới hạn: origination, export và BGP plan — 2026-11-20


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

## Tiếp tục ba mục — 2026-11-24

**Cập nhật sau calibration:** đã đối chiếu16/16control:8reference pass,8fault
đúng target,0environment error,0disagreement,không thiếu evidence,restore pass.
Đã freeze manifest `1f33691f6c721a3d525207d9d28f3030ed10d2425955d955ae08ee3b64d0e695`
với5484artifact hash.0modelcall; chưa có kết quả đối chứng mới.
[Receipt calibration](../../results/dev-hybrid-calibration-20261124/summary.json).
Bước tiếp theo: `bash ops/run_dev_hybrid.sh run --max-calls 2`.
Các mô tả “chưa calibration/freeze” bên dưới là trạng thái trước lượt Terminal.

| Mục | Đã thực hiện | Chưa đạt |
|---|---|---|
| Coverage R2 | Wire v4 add/remove prefix chính xác; witness selected/installed BGP route với active/FIB next-hop và origin khác nối trực tiếp trong public topology | Hai call7B đều remove rồi add lại cùng R2/H2, không đổi quyết định; chưa sửa được coverage |
| Full grader | Candidate mới schema/syntax/scope pass, Batfish vẫn E; hash năm module grader giữ nguyên | Không có full pass mới; không replay native lab cho candidate giống hệt parent |
| Đối chứng8dev | Controller opt-in, manifest72trajectory và preflight8input;9test controller/contract đạt | Calibration0/16, trajectory0/72, chưa freeze; cần Terminal sudo |

[Receipt và hash](../../results/dev-hybrid-preparation-20261124/summary.json).
Hai diagnostic giữ riêng: `runs/bgp-prefix-adaptation-20261124-01`
(3901/107token,26.784s API), `runs/bgp-origin-witness-20261124-01`
(4106/108token,22.797s API). Không bỏ thao tác add để tự sửa output model.
Không gọi lại hai run này. Native rule lab trước vẫn pass, Batfish vẫn E.

Phương pháp mới `dev-hybrid-plan-or-edit-v1` trong
`runs/dev-hybrid-20261124-02`: Vietnamese dev, Qwen2.5 7B Q4_K_M,
context12288/output3072, temperature0/seed539; digest/options đầy đủ ở manifest.
BGP initial full IR, repair full IR hoặc literal edits v4; renderer capacity64
giữ interface/address public base, không bổ sung quyết định mạng. Static/path
raw FRR v1, OSPF raw FRR v4 theo recipe cũ. Đây là phương pháp tổng hợp mới,
không phải đối chứng đơn yếu tố với primary4B. B0/primary/history giữ nguyên.

B1/A1/A2 dùng cùng initial theo ca. B1 một call; agent tối đa5repair.
A1 chỉ literal `FAIL`; A2 tối đa8finding duy nhất và witness nếu đủ evidence.
History cố định initial + latest own output/current IR. Guard context trước
mỗi call, kiểm token API và loaded-model digest/context sau call. Coverage chỉ
cho phép tiếp tục khi có evidence đủ điều kiện; verdict E gốc vẫn giữ nguyên.
Candidate lặp dừng `stagnated`, mốc1/3/5 chưa sinh là null. Không đổi settings.

159BGP unit/contract tests +9hybrid/controller tests đạt; chưa thay lab thật.
Mock kiểm tra B1 không sinh lại, A1 không nhận lỗi chi tiết, pause/resume, lock
bị chiếm không cleanup và không freeze khi thiếu controls. Cả8initial context
1107–2968token, đủ reserve3072+margin64. Preflight `...-01` được giữ tại chỗ,
0call/0control; chỉ `...-02` dùng runner hoàn chỉnh. Không sửa manifest cũ.

Lệnh tiếp theo, calibration không gọi model:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_dev_hybrid.sh calibrate
# Chỉ khi16controls đúng và restore pass:
bash ops/run_dev_hybrid.sh freeze
bash ops/run_dev_hybrid.sh run --max-calls 2
```

Calibration:8reference độc lập +8fault có target, BGP thêm sender-export tester.
Control sai thì giữ kết quả và dừng; không retry tự động. Freeze hash toàn bộ
evidence. Mỗi phiên run mặc định2call, tổng tối đa312call/72trajectory.
Sau khi review phiên đầu, dùng `resume --max-calls 2` hoặc chọn ngân sách phiên
lớn hơn; không tự mở campaign nhiều giờ.

```bash
bash ops/run_dev_hybrid.sh stop
bash ops/run_dev_hybrid.sh status
# Chỉ tắt máy khi safe_to_power_off=true:
# active_project_lock=false, inflight=null, restore.status=pass.
# Sau mở máy:
bash ops/run_dev_hybrid.sh resume --max-calls 2
runs/batfish-venv/bin/python ops/report_dev_hybrid.py
```

STOP đợi candidate hiện tại hoàn tất và restore. Mất điện giữa operation giữ
inflight và từ chối tự sinh lại: cần audit response/evidence trước khi tiếp tục.
Log health/restore và artifact từng call ở run mới. Reporter tách raw IR schema,
syntax và full verdict; CI chỉ khi đủ72terminal,10000bootstrap theo ca trong
từng nhóm, giữ ba repeat. Tổng hợp regression/breakage trong reporter mới còn
thiếu, ghi unavailable. Chưa freeze/chọn phương pháp, chưa sẵn sàng nộp.

## Kết luận hiện tại — full verified PASS BGP02, bàn giao 2026-11-22

**`dev_ebgp_prefix_02` đã đạt full verified PASS** sau chuỗi diagnostic có giám sát: syntax, protocol scope, Batfish, lab và sender-export đều pass; 0 bất đồng, restore pass. [Proof và hash](../../results/bgp-policy-and-coverage-20261121/full-pass-proof.json) lưu 205 artifact (189 lõi grading/lineage và bổ sung context/runtime/input-pins), toàn bộ 237 tham chiếu evidence của 181 check. Grader chính giữ nguyên hash so với pilot đã đóng. Renderer không đổi và không tự sửa quyết định mạng; update cuối do model chọn, client áp đúng giá trị theo device ID.

Đây là **một ca dev trong chuỗi phát triển có thay đổi contract**, không phải một quỹ đạo A2 đã freeze trước toàn bộ chuỗi, không chứng minh tốt hơn B1/A1 và chưa đủ để chọn phương pháp tổng quát. Proposal yêu cầu đo trung thực, không mặc định agent phải thắng. Pilot cũ vẫn **0/6 full pass, 6 coverage errors, 0 repair**, không bị đổi verdict. Primary structured288/Vietnamese216/B0 giữ nguyên.

Có thể xem proof mà không gọi model/lab bằng `python3 scripts/demo_bgp02_fullpass.py`. Cần raw artifacts local; clone Git đơn lẻ chưa đủ. Fresh-host reproduction, controller chung/đối chứng8dev và bộ nộp cuối vẫn còn phải nghiệm thu; chưa ghi “sẵn sàng nộp”.

Nguồn: bản đã nộp `/home/xuandong/4_Ai_UngDung/Doan/docs/Group12_Proposal.pdf`, 3 trang, SHA256 `28cb9b5b018abad999c8775e1b3a1a357fea70cad08e9b3658bd46dcd5cf73a4`; đề `/home/xuandong/4_Ai_UngDung/Doan/docs/NT539.R11_DeTai_CuoiKy.pdf`, mục A1 và yêu cầu sản phẩm/rubric, SHA256 `518fac5a9aac95f0be10535635061086dbf41fa94e204074f326160fdf8b87bf`. Đã đọc lại toàn bộ proposal và phần đề liên quan. DOCX lịch sử không bổ sung cam kết. Proposal §1 không mặc định agent tốt hơn baseline; §3/7 coi 6–8B là mở rộng; Việt–Anh dev và B0 SyNET gốc vẫn là cam kết. Hybrid này là thử nghiệm mở rộng biểu diễn, không thay primary hay B0.

## A. Origination: bằng chứng đã có và phần chưa chứng minh

Image pin: `batfish/batfish@sha256:105a13d2f6581c7eb82cc36c413c09cdb81044f210f9155f5bf1d148aa726dbb`; image ID `sha256:b77e52fd1ab80efcb33b47b3405bf8d899a14edc5d536ba679a77e9838c68dc9`; label version `2026.11.09.3904`, tag `8dfc9d8`, truy thành commit `8dfc9d8dc4b4b7713ef9da4cbc21006c6bc017d9`. Health bằng truy vấn thật đã pass.

`FrrConversions.java` ở commit người dùng cung cấp `735d69e0fbdf7ea9427fcff4855bb51f52a81fc2` và commit từ image label có nội dung byte-identical, SHA256 `be2822d2c91ef1ed6ab0952dc29f0b5f2f2d0e49acad56da369f0313c8f96294`. Source có unconditional network, main-RIB independent policy và DiscardNextHop. Đây là provenance source/label, **chưa chứng minh binary hoặc semantics runtime tương đương**. [URL và hash](../../results/bgp-plan-study-20261120/source-provenance.json).

Đã chuẩn bị tám biến thể: connected/static chính xác với next-hop liền kề/no backing/learned-BGP × import-check on/off. Hai biến thể learned-BGP giữ counterexample transit đã quan sát, nhằm phân biệt trường hợp chỉ có route BGP. Peering/policy và các router khác cố định. Connected thêm loopback R2 trong cả cấu hình và topology diagnostic của Batfish; không sửa topology primary. Không xóa network candidate, không thay lab vào kết quả Batfish, không bỏ coverage guard v5.

CLI probe trên FRR pin `10.7.1_git`: running-config/main-RIB/BGP-RIB/advertised-routes JSON được nhận. `show bgp ipv4 unicast import-check-table json` trả unknown command; ghi unavailable, không biến exit0/JSON rỗng thành bằng chứng đúng. Raw probe: `runs/bgp-plan-study-20261120/cli-probe/`. Launcher lưu CLI mọi router và query main/BGP RIB R2 riêng cho mỗi biến thể. Chưa có kết luận cơ chế runtime trước khi đọc kết quả lab. Không fork engine trong đợt này.

## B. Export: phân biệt ba phát biểu

Không có prefix trong RIB nhận chỉ chứng minh RIB nhận thiếu prefix tại thời điểm đo. Nó không chứng minh outbound policy deny, cũng không chứng minh sender chưa quảng bá. `sender-export-grader-v1`, tổng hợp bằng `bgp-hybrid-export-v1`, bổ sung:

- BGP session Established và advertised-routes từ đúng sender/peer; kiểm tra schema/counter, không chấp nhận `{}`.
- Prefix có sẵn ở BGP RIB của một router thực sự khai báo originate, tránh kiểm tra rỗng.
- `bgpPeerConfiguration` lấy chính Export_Policy gắn với Node/Remote_IP; gọi `testRoutePolicies` chiều OUT với route cụ thể. Không đoán tên map. Yêu cầu deny tại router khai báo originate; policy transit là diagnostic, tránh thêm điều kiện mọi transit phải deny.

API đã thử thật: policy OUT của reference BGP02 trả DENY cho prefix H2; API có sẵn trên image hiện tại. Probe: `runs/bgp-plan-session-20261120/policy-api-probe/`. Python policy trace không thay Batfish/lab.

Bộ mười control gồm hai positive và sai ASN, self-neighbor, thiếu peer, thiếu originate, leak, policy không gắn, đảo deny/permit và sender-allow/receiver-deny. Control cuối bắt buộc bộ kiểm legacy full pass nhưng grader mới fail; nếu không quan sát đúng, calibration dừng trước model. Không đổi verdict lịch sử.

## C. Vòng sửa lặp: payload thật

[Audit máy đọc được](../../results/bgp-plan-study-20261120/payload-audit.json) đọc request/raw-response/candidate/record của BGP02 vòng3–5. Options giống nhau; raw response file khác metadata nhưng assistant content và cả sáu candidate giống nhau, không router nào thay đổi. Vòng4–5 có messages khác hash nhưng bằng nhau sau chỉ chuẩn hóa đường dẫn. Vòng3–4 messages còn khác; error set đã lọc evidence giống nhau. Do đó chưa có bằng chứng feedback mạng thay đổi đáng kể mà model vẫn bỏ qua. Không gọi khác đường dẫn là chiến lược sửa mới.

Hybrid giữ tối đa hai lần thử trước; nếu context không đủ, bỏ đúng cặp cũ nhất rồi đo lại, không cắt public input. A1 user feedback chỉ literal `FAIL`. A2 tối đa sáu lỗi gốc, ưu tiên schema/syntax/scope rồi peer/export; kèm ID thiết bị/peer khi định vị được. Mỗi call đo tokenizer trước, xác minh context model thực sau call. Dừng ở pass, environment/coverage error, semantic candidate cycle hoặc hết5repair; `stagnated` là stop reason của fail. Mốc chưa sinh giữ null.

## D/E. Output contract, controls và pilot

`schemas/bgp-plan-v1.json`, `prompts/bgp-plan-v1.txt`, renderer/feedback v1 được version hóa. Model chọn ASN, peer, activate, originate, policy rules theo thứ tự và default action. Renderer chỉ giữ byte-prefix base công khai và hạ quyết định sang FRR. Validator kiểm tra cấu trúc/tham chiếu/IPv4, không sửa ASN/IP, thêm peer hay chuyển originate về đáp án. Control generator chỉ dùng cho evaluator; không đi vào model request. Không dùng reference làm base.

[Offline controls](../../results/bgp-plan-study-20261120/offline-controls.json):

| Control | FRR parser/daemon | Batfish legacy offline |
|---|---|---|
| BGP01 positive | pass | pass |
| BGP02 positive | pass | pass |
| BGP02 đảo deny/permit | pass | fail |
| BGP02 sender-allow/receiver-deny | pass | pass — thiếu phép kiểm export |

186 unit/contract tests pass; Bash syntax, Python compilation, health query và summary không nội suy vòng chưa sinh đã kiểm tra. Đây chưa là full lab calibration.

Pilot bị khóa sau calibration: hai BGP dev × B1/A1/A2 ×1repeat; tối đa6trajectory/26generation; B1 một call, agents tối đa5repair. Qwen4B digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`, context12288/output3072/temp0/seed539/top_k40/top_p0.9/repeat_penalty1.0, giữ cấu hình dev đã dùng. Không nâng model/context trong pilot. JSON Schema truyền qua `format` và validate lại client; grammar/API runtime chưa được chứng minh trước call đầu. Bị từ chối thì giữ environment error, không fallback sang contract khác.

Manifest local `runs/bgp-plan-study-20261120/manifest.json` khóa code/data/schema/prompt/feedback/grader/model/options. Có một manifest tiền triển khai được giữ riêng; chỉ bản cuối được dùng, chưa sinh model. Mỗi call lưu payload/preflight/raw IR/raw response/hash/config/render/evaluation/token/time. Phân biệt raw IR valid, rendered syntax valid, intent/regression/full pass. Summary cộng token thực, thiếu metric để null. Không nhập vào primary structured288/Vietnamese216, không sửa B0.

## Chạy, dừng và tiếp tục

Máy hiện tại đã có dependencies; thêm `jsonschema==4.10.3` vào repo venv, không cài system. Chưa nghiệm thu fresh-host. Script không tự tải weights/image hay đổi host route/driver/firewall.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_plan_study.sh calibrate
# Chỉ khi calibration đạt; một phiên tối đa2call, không mở campaign nhiều giờ:
bash ops/run_bgp_plan_study.sh pilot
# Terminal thứ hai, yêu cầu dừng sau bước hiện tại và restore:
bash ops/run_bgp_plan_study.sh stop
bash ops/run_bgp_plan_study.sh status
# Sau mở máy, tiếp tục checkpoint, không sinh lại vòng đã lưu:
bash ops/run_bgp_plan_study.sh resume
```

Mỗi phiên có ngân sách1800giây, không bắt đầu call nếu còn dưới1100giây; call tối đa900giây, lab step/restore có timeout riêng. **Không phải hard deadline30phút**: bước đang chạy và restore có thể kéo dài phiên. Đừng bắt đầu pilot sát lúc tắt máy. Chỉ tắt khi status in `safe_to_power_off: True`. Stop không kill cứng giữa call; đợi call/tool hiện tại và restore. Nếu mất điện giữa call, runner chặn retry tự động để audit response không chắc chắn; giữ marker/run tại chỗ. Session/log/restore được ghi dưới run; lệnh không chạy lại campaign cũ.

## Nghiệm thu và điểm dừng

| Hạng mục / nguồn | Chức năng đã triển khai | Tính đúng công cụ đã kiểm chứng | Hiệu quả model đo được |
|---|---|---|---|
| Origination (chẩn đoán A, hỗ trợ proposal §4/6) |8 biến thể, capture và provenance |Source/CLI/API có evidence; 8runtime contrasts đã có RIB/advertisement; parser import-check chưa hỗ trợ |Không gọi model |
| No-export (proposal §2/4, thử B) |Sender advertised + peer-bound OUT policy, grader riêng |Offline counterexample xác nhận điểm yếu legacy; 10/10control calibration đúng kỳ vọng |Chưa đo với grader mới |
| Sinh–kiểm chứng–sửa (A1 đề; proposal §4/5) |IR/renderer/short history/stagnation/checkpoint opt-in |186 tests +4 offline control; lab controls đã đạt |0call hybrid tại mốc đóng calibration, chưa có full pass hay repair gain mới |
| Thống kê pilot (proposal §5/6, phạm vi nhỏ mới) |Round/hash/token/time và mốc null |Summary kiểm tra; chưa có dữ liệu model |1repeat không đủ kết luận tổng quát/CI |
| Sản phẩm cuối (đề; proposal §7) |Mã và launcher/report này |Fresh-host, demo/video, review bộ nộp còn thiếu |Không lấy model fail làm BLOCKED vô hạn |

Sau tối đa6trajectory/26call kết thúc, báo cả negative và coverage/disagreement. Nếu có tín hiệu tốt thì mới chuẩn bị đối chứng đủ8dev trước freeze/chọn phương pháp; không mở eval trong đợt này. Nếu không, handoff lấy đúng một reproducer/payload/feedback/version, không chuyển toàn bộ lịch sử. Bảng nghiệm thu toàn đồ án vẫn ở [acceptance](../acceptance/README.md); các kết quả18/11 giữ nguyên, không được gọi là đã sửa engine hoặc đã nâng score.

## Cập nhật sau calibration root và revision2

Lần1 đã restore pass, model calls0. Positive BGP01/BGP02 **full pass với grader mới**; wrong-ASN, self-neighbor và missing-peer fail đúng. Negative missing-originate ban đầu nhắm R5 vốn không originate: cấu hình không thay đổi và pass. Đây là lỗi fixture của đợt này; không sửa verdict hoặc coi thành fail. Control thay thế xóa originate H3 ở R6, lưu output mới.

Connected diagnostic gặp `ip link add lo` trong syntax namespace đã tồn tại; sửa syntax checker chỉ bỏ tạo dummy cho interface `lo`, vẫn thêm địa chỉ và kiểm tra daemon. Static diagnostic bị BGP-only scope chặn; revision2 chỉ cho static backing trong diagnostic này, không mở scope cho candidate pilot. Connected sau sửa qua syntax; assertion địa chỉ loopback ghi nhận thêm127.0.0.1/8 nên aggregate lab fail vẫn được giữ. Điều đó không xóa được evidence connected/main-RIB thực tế, và không được gọi full pass.

Run bổ sung `runs/bgp-plan-study-20261120-02` giữ nguyên tám variant cấu hình, chỉ chấm lại connected/static vì execution trước không hợp lệ. Tái dùng5control đã đạt và4diagnostic absent/learned; hash3674file evidence, config và verdict được kiểm tra trước chạy. Manifest/output cũ giữ tại chỗ. `ops/bgp_plan_continue.py` ghi lý do thay đổi và retires control vô hiệu; renderer/schema/model/options/feedback không đổi. Launcher trong báo cáo hiện trỏ revision2. Không chạy lại campaign primary.

[Bằng chứng RIB/advertisement đã trích](../../results/bgp-plan-study-20261120/origination-observed.json): ở absent-on, FRR có entry local không valid, không quảng bá; absent-off entry valid/best và quảng bá tới ba peer, main RIB R2 vẫn không có prefix. Batfish cả hai đều trả BGP BEST với next-hop discard và main RIB rỗng; parser báo không nhận cú pháp import-check. Learned-BGP/on có route học thực sự trong main RIB FRR nhưng BF chọn local discard và không có route main ở R2. Đây là quan sát runtime cụ thể, phù hợp đầu mối source unconditional network; chưa phải chứng minh mọi hành vi origination của binary. Giữ guardv5 và reproducer, không sửa snapshot để giả đồng thuận.

Đã commit/push code `caf2dbf` và báo cáo đầu `2725b74` lên origin/main; revision2 sẽ có commit riêng sau checks. Bảy thay đổi staged ban đầu vẫn giữ nguyên blob. Các chỉnh sửa README/progress/troubleshooting/acceptance trên tài liệu làm việc cũ giữ local để tránh gom công việc khác vào commit này.

### Đóng calibration revision2

[Calibration summary](../../results/bgp-plan-study-20261120/calibration.json): **10/10control đúng kỳ vọng**, hai positive full pass và tám negative fail, đã restore pass. Có5control tái dùng hash-verified,5control mới; control no-op cũ không nằm trong mười control hợp lệ. Masked sender-allow/receiver-deny: legacy full pass, grader mới fail; R4 quảng bá192.168.2.0/24 tới10.6.3.1 và10.6.4.2, bound export policy OUT trả PERMIT. Đây là bằng chứng tính đúng phép kiểm mới, không phải hiệu quả model.

| Nguồn / phần | Đã triển khai chức năng | Đã kiểm chứng công cụ | Hiệu quả model đo được |
|---|---|---|---|
| A origination / proposal§4/6 |8biến thể và captures |FRR runtime và BF RIB có tương phản; giữ parser/coverage/loopback assertion failures |Không áp dụng model |
| B no-export / proposal§2/4 |Sender advertised + peer-bound OUT |Positive/negative và masked-import control đã qua calibration |Chưa đo model bằng grader mới |
| C/D/E hybrid / mở rộng opt-in |IR/renderer/history/stagnation/session |186test +2test summary,9test mới chạy trong gói commit riêng;10control đúng |0call ở thời điểm đóng calibration; không tuyên bố repair gain |
| Bàn giao cuối / đề và PDF§7 |Code/launcher/report/checkpoint |Fresh-host/demo-video/review bộ nộp chưa nghiệm thu |Pilot đủ6trajectory còn phải hoàn tất |

Với cửa sổ mở máy còn ngắn, dùng một call rồi restore:

```bash
sudo runs/batfish-venv/bin/python ops/bgp_plan_study.py resume --pilot --seconds 1200 --calls 1
```

Đây chỉ là phần đầu pilot. Toàn bộ pilot có trần26call; nếu mỗi call dùng hết900giây thì riêng generation đã6,5giờ. Không tự chạy trọn số đó trong phiên mở máy này. Các phiên sau dùng launcher resume, vẫn trần2call/phiên và checkpoint chung, không sinh lại phần đã lưu.

### Pilot call đầu đã hoàn tất; dừng phiên ở checkpoint

[Summary](../../results/bgp-plan-study-20261120/pilot-first-call.json): BGP01–B1 initial,1generation,0repair. IR schema **pass**, rendered FRR syntax **pass**, protocolscope **pass**, lab **fail**, Batfish **environment_error** (origination coveragev5), export scope **pass/not-applicable** vì BGP01 không có deny-export intent. Verdict cuối **environment_error**,0disagreement được ghi. Không lấy cú pháp render đúng làm raw-FRR model syntax accuracy.

Model chọn thêm originate H2 tại R2 và có13/13peer thiếu import hoặc export policy; FRR ghi Established nhưng peerState Policy và không đạt convergence. Không sửa các quyết định đó trong renderer. Coverageerror không biến thành lời nhắc để sinh lại B1. Không gọi kết quả này là bằng chứng renderer cải thiện intent success hoặc A2 tự sửa tốt hơn.

Chi phí duy nhất đã đo:3129input/1923outputtoken; API208.424giây, HTTP208.425giây, tool99.776giây. Tổng hai thành phần đo được308.201giây; end-to-end bao gồm overhead/preflight/restore chưa đo riêng để null, không giả bằng tổng đó. Context thực12288 đã xác minh. Restorepass, không còn runner của phiên. Còn5trajectory chưa sinh; đối tượng pending0round trong state không phải một lượt đã quan sát.

Minimal handoff của quan sát này: `runs/bgp-plan-study-20261120-02/pilot/dev_ebgp_prefix_01--B1/round-0/` chứa payload,preflight,raw-response,ir,configs,evaluation,record; summary Git lưu hash. B1 không có feedback gửi model. Expected: toàn bộ intent/regression qua syntax/BF/lab. Observed: schema/syntax qua nhưng model chọn mạng sai và chạm vùng coverage. A1/A2 chưa chạy nên **không có feedback/repair mới để bàn giao hoặc kết luận**. Không cần lặp lại10control hay8variant đã đóng.

Sau mở máy: `bash ops/run_bgp_plan_study.sh resume` tiếp tục A1 của BGP01, không sinh lại B1 đã lưu. Vẫn tối đa2call/phiên. Không chạy cả25call tối đa còn lại một cách không giới hạn. Các bước bàn giao còn thiếu: hoàn tất6trajectory pilot trước kết luận hiệu quả; đối chứng8dev nếu có tín hiệu tốt; fresh-host reproduction, demo/video và review bộ nộp. Model fail/coverage không làm toàn đồ án BLOCKED vĩnh viễn; primary và score cũ không thay đổi.

## 2026-11-21 — BGP01 B1/A1/A2 đã có kết quả, không retry

[Summary/hash](../../results/bgp-plan-study-20261120/pilot-progress-20261121.json):3/6trajectory đã quan sát, cả ba BGP01 đều environment_error ở initial; raw IR/syntax/scope pass, lab fail và Batfish origination coverageerror. Messages/options, semantic candidate và toàn bộ config hash giống nhau. A1/A2 chưa gửi feedback hoặc thực hiện repair vì quy tắc đã khóa dừng ở coverageerror. Không dùng kết quả này để kết luận structured feedback kém; phép so sánh hiệu quả sửa chưa được quan sát.

Đây không phải lỗi Ollama/Batfish bị sập sau mở máy. Model tiếp tục chọn nonconnected originate tại R2, thiếu policy/peer và không đáp ứng intent trên lab; coveragev5 giữ trạng thái chưa mô hình hóa thay vì ép một verdict thuận lợi. Tổng3call:9387input/5769outputtoken, API552.538giây; có restorepass. Giữ cả ba kết quả, không tái sinh cùng payload để tìm đáp án khác.

`bash ops/finish_bgp_plan_pilot.sh` hoàn tất đúng các trajectory BGP02 chưa sinh, không mở lại BGP01. Wrapper không đổi model/schema/renderer/grader/feedback/stopping policy: mỗi child vẫn trần2call/1800giây, tổngtrần26call. Có log từng session và STOP giữ nguyên giữa các session; không tiến triển/restorefail/inflight không chắc chắn thì dừng. Chỉ việc khởi động lại launcher mới xóa STOP theo hành động resume rõ ràng. Launcher có thể chạy nhiều phiên, thời gian tùy số vòng thực sự sinh; vẫn dùng lệnh stop/status hiện có khi cần ngắt.

Trong phiên công cụ21/11, `sudo -n true` yêu cầu mật khẩu nên không tự thực hiện lab root; đã chuẩn bị launcher để người dùng chạy Terminal. Các checks offline và tổng hợp vẫn thực hiện độc lập. Phải hoàn tất3trajectory BGP02 còn lại trước khi đóng pilot hoặc thiết kế phiên bản mới; không âm thầm đổi chính sách để làm A1/A2 sửa trên cùng run đã freeze.

## Kết thúc pilot — bằng chứng và handoff tối thiểu

[Summary cuối, hash và chi phí từng trajectory](../../results/bgp-plan-study-20261120/pilot-final.json). Mẫu số2ca dev ×3phương pháp ×1repeat =6trajectory; tổng6generation, không dùng hết trần26vì cả6 dừng ởcoverage. Raw IR6/6valid; rendered syntax6/6valid; lab0/6pass; full0/6pass; final6environment_error. Hiệu quả sửa **unavailable**, không phải0%: số quỹ đạo tới bước feedback/repair là0. Một repeat không đủ để kết luận tổng quát; không bootstrap hoặc nhập vào score primary.

BGP01 ba initial request/options và candidate giống nhau. BGP02 request/options vẫn giống giữa ba mode, nhưng B1 khác A1/A2 ở prefix trong rules p3/p5/p6/p7; A1 và A2 có semantic candidate giống nhau. Đây là biến thiên initial output quan sát được, **không phải hiệu quả feedback**: chưa có feedback gửi model ở cả sáu lượt. Không đổi seed/temperature và không chọn output thuận lợi hơn.

BGP02 cả14peer thiếu export attachment, R2 model originate thêm192.168.3.0/24 không nối trực tiếp. FRR default deny giải thích việc không quảng bá H2, vì vậy export assertion có thểpass trong khi kết nối cần giữ vẫnfail. Không coi export riêngpass là đáp ứng toàn intent; reachability/prefix/peering vẫn được giữ. BGP01 có13peer entries và policy thiếu, cùng nonconnected originateH2 tạiR2. Renderer giữ nguyên các quyết định này.

Ba điểm kết luận:

1. Chức năng: IR/schema/renderer, feedback/history/stopping, checkpoint và restore đã triển khai. Raw-FRR mặc định không đổi.
2. Tool: renderer có positive/negative thực; sender-allow/receiver-deny bị grader mới bắt; giới hạn origination BF có8variant/evidence và guardv5. Không tuyên bố engine đã sửa.
3. Model: chỉ chứng minh initial IR/syntax hợp lệ; chưa có fullpass, fail→feedback→repair→fullpass hoặc cải thiện intent/regression. Controller đã khóa dừng trêncoverage nên pilot không nhận diện được tác động của feedback.

**Handoff ngắn cho công cụ khác (không cần cả repo lịch sử):**

- Đọc `schemas/bgp-plan-v1.json`, `prompts/bgp-plan-v1.txt`, `src/a1_intent_routing/bgp_plan.py`, `bgp_plan_feedback.py`, `bgp_origin_coverage.py`, `ops/bgp_plan_study.py`; pins/versions/hash trong manifest và summary cuối.
- Model4B digest/options không đổi. Input public BGP02 ở `data/benchmark/dev/dev_ebgp_prefix_02/public.json`, topology/base đi kèm; không gửi oracle/reference cho model.
- Candidate tối thiểu: `runs/bgp-plan-study-20261120-02/pilot/dev_ebgp_prefix_02--B1/round-0/` có payload/raw-response/IR/rendered config/evaluation. Expected: giữ reachability và no-exportH2 đồng thời. Observed: syntaxpass, exportpass do defaultdeny, labfail, BFcoverageerror do networkR2. Feedback/repair mới không tồn tại; không bịa payload feedback để gọi là evidence đã chạy.
- Engine reproducer: absent-on/off và learned-bgp-on trong `runs/bgp-plan-study-20261120/origination/`, BF/lab captures được trích ở `origination-observed.json`. Cần giữ rõ valid/local/learned route và advertised-prefix, không chỉ membership trong BGP RIB.
- Đã đóng10control và8variant; không yêu cầu chạy lại. Các hướng raw-FRRv1/v4/v9/v10, context/literal/compiler và hybridplanv1 đã có hồ sơ âm/giới hạn; không tiếp tục nối chỉ dẫn FRR để cứu cùngrun.
- Hai ý tưởng cần thiết kế/phê duyệt như **phương pháp phiên bản mới**, chưa triển khai/chưa chứng minh: validation quyết định bằng public topology và semantics FRR để bắt các vi phạm hỗ trợ được trước coverage gate (không tự điền đáp án; không mặc định nonconnected origin là sai); hoặc controller cho sửa lỗi lab đã chứng minh ngay cả khi còn coverage chưa hỗ trợ, vẫn giữ finalenvironment_error cho tới đủ kiểm tra. Phải chốt quy tắc trước pilot khác, giữgrader/oracle/primary cũ; không sửa sáu verdict này.

Không mở rộng8dev/eval để chọn phương pháp trong đợt này vì chưa có tín hiệu cải thiện full intent. Việc còn thiếu của bộ nộp: đối chiếu acceptance toàn dự án, fresh-host reproduction, review báo cáo/slide/demo-video. Kết quả model âm không phải lý do BLOCKED toàn đồ án vĩnh viễn; còn quyết định phương pháp tiếp theo cần một thiết kế có thể kiểm chứng riêng.

## Nghiên cứu khắc phục sau pilot — public necessary precheck, 2026-11-21

Hướng ưu tiên: kiểm tra lỗi public đã chứng minh **trước** Batfish, thay vì đổi environment_error thành fail hoặc bỏ coverageguard. `bgp_public_precheck.py` / `bgp_public_feedback.py` là opt-in mới, chưa nối vào pipeline mặc định hoặc sáu trajectory đã đóng. Không thay renderer/schema/prompt sinh ban đầu/model/options; không đọc oracle/reference trong precheck và không thay quyết định IR.

Tài liệu FRR về [ebgp-requires-policy](https://docs.frrouting.org/en/latest/bgp.html#require-policy-on-ebgp) mô tả policy hai chiều cho profile traditional; thiếu outgoing filter làm route không được quảng bá. Tài liệu current chỉ là đối chiếu, không thay calibration pinnedimage. Đã đối chiếu imageID/digest10.7.1 trong lock và sáu running-config thật từ positive control, tất cả traditional. Precheck chỉ nhận profile đã calibrate; profile/phạm vi lạ trảenvironment_error.

Bộ kiểm cần thiết gồm: schema/IDs, ASN cố định và đủ peer IPv4 ở cả hai đầu theo public all-inter-AS constraint, khai báo network LAN công khai ở đâu đó, và chứng minh các đường policy đều chặn LAN cần trao đổi. Policy trace chỉ áp dụng IR exact-prefix/ordered/default action đã renderer hỗ trợ. Nếu mọi eBGP export binding đều deny một LAN công khai cần trao đổi thì không thể có truyền prefix giữa các AS, ngay cả giả sử tất cả originate đều đủ điều kiện. Tương tự kiểm import toàn cục hoặc mọi import của một router nonlocal/nonorigin đều deny. Đây là điều kiện cần, không phải solver/path/oracle.

Không bắt mọi peer phải permit: một hướng thiếu policy riêng lẻ chỉ là diagnostic, nếu còn hướng cho phép thì check cần thiết có thể pass. Không suy vị trí originate đúng, không đánh nonconnected origin là sai FRR: chỉ cảnh báo coverage, giữ quyết định và guardv5 cho bước sau. Extra/multihop peer chưa calibrate làm dừng kết luận policy toàn cục. Ban/no-exportH2 và khả năng quảng bá thực tế vẫn do mandatory sender-export/Batfish/lab chấm.

[Replay offline](../../results/bgp-public-precheck-20261121/offline-calibration.json):2/2positive không bị bác;5/5negative trong phạm vi bị bắt;3negative export còn lại passprecheck theo thiết kế nhưng vẫnfailgrader thật. Cả6IR model cũ được phát hiện lỗi cần sửa trướccoverage; byte cấu hình trước/sauprecheck không đổi. Mẫu này vẫn chỉ2ca, không phải16bài toán độc lập. 15test mới +192test trước =207test pass; thêm3test bảo vệ probe mộtcall đãpass. Chưa có bằng chứng model sửa thành công từ replay này.

BGP01 có lỗi thiếupeerR5→R2 và mọi export đều defaultdeny. BGP02 có14peer nhưng toàn bộ export attachment lànone, chặn H1/H3 dù import policy đã có. Đây là lỗi quyết định độc lập với vùng chưa hỗ trợ của originate tạiR2. Feedback mới A1 chỉ literalFAIL; A2 nhận rooterrors/IDs từ publicprecheck và chỉ thị trảIR đã sửa, không FRR hints hay đáp án tham chiếu. Feedback này không nhận environment/coverage hoặc B1.

Đã khóa mộtprobe A2 chẩn đoán, `runs/bgp-public-repair-probe-20261121-02`: dùng initial BGP02–A2 đã lưu, cùng initialmessages/model/digest/options/schema, thêm candidate thật và feedbackpublic. Đây là saved-initial diagnostic của phương pháp mới, không phải quỹ đạoA2 chính thức hoặc đối chứng B1/A1/A2 mới. Trần1generation, deadline900giây, context preflight5138token/12288/output3072. Không retry; không lab/reset/sudo. Nếu precheck mới pass mới chạy syntax/Batfish offline; dù chúng pass vẫnchưa fullpass khi thiếu lab. Một chuẩn bị01 chưa gọimodel được giữ riêng, superseded trướcgeneration để thêm binding image/profile rõ ràng; call duy nhất ở02.

### Kết quả một A2 diagnostic với public feedback

[Summary và delta thực](../../results/bgp-public-precheck-20261121/single-repair-probe.json): mộtcall,5138input/1767outputtoken; API361.603giây, khoảng370.671giây từ marker đến hết các bước diagnostic (không gọi là end-to-end intent gồm mọi overhead). Model đã đổi14peer.export từnone sang các policyIDp1–p7. Hai lỗi public `all_export_blocked:192.168.1.0/24` và `...192.168.3.0/24` biến mất; precheckpass, IRvalid, FRRsyntaxpass. Đây là thay đổi quyết định thực sự sau feedback khác nội dung, không phải đổiformat/hash đường dẫn.

Nhưng còn giới hạn: R2 vẫnnetwork192.168.3.0/24 khôngconnected; model tự thêm10.6.6.0/30 tạiR1/R6, chưa chứng minh bảo toàn mọi quyết định trước. Batfish giữorigination coverageerror và báo prefixH2/H3/path violation. Đặc biệt không được lấy precheckpass làm no-exportH2 hoặc fullpass: các map ởR4 chưa có denyH2 theo intent, cần advertised-routes/BFpolicy/lab xác nhận. Kết quả hiện tại vẫn environment_error, labnotrun, fullverifiedpassfalse. Không gọi thêm model để chọn đáp án khác.

Root launcher đúngmộtcandidate đã chuẩn bị và kiểm tra phần khôngroot:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_public_probe_lab.sh
```

Plan/log/summary/restore ở `runs/bgp-public-repair-lab-20261121-01`. Khônggeneration; kiểm byteconfig khớpIR, hashes source/candidate/grader/public/oracle và syntax/precheck trước replay. Dùng nguyên grader syntax/scope/lab/Batfish/exportv1 vàcoveragev5, không lấy bên thuận lợi khi bất đồng. Caller giữ lablock; lockrejection không chạycleanup. Một lượt đãstarted bịtừchối retry tựđộng; preservepartialresults. `sudo -n true` hiện yêu cầu mật khẩu nên cần Terminal người dùng, không hỏi lại quyền sửafile.

Bước tiếp theo saulab: đối chiếu lỗi đã hết/lỗi mới và regression, rồi mới chọn thiết kế thử nghiệm mới cho hai agent. Chưa mở đối chứng8dev, chưafreeze chọn hybrid, chưare-evaluate primary. Nếu chỉ sửa một phần, giữ cả trước/sau; không coi được14attachment là đạt toànintent.

### Lab đã hoàn tất: reachability cải thiện, no-export hồi quy

[Before/after cùngcase và evidence](../../results/bgp-public-precheck-20261121/lab-comparison.json): sau duy nhất1A2diagnostic, **cả hai chiềuH1↔H3 chuyểnfail→pass trên lab**, convergencefail→pass. Các lỗi lab prefixH1/H3 banđầu khôngcòn; lab cònfailprefixH2. Đây là sửa được chức năng thật trong candidate này, không chỉ làsyntax/IR đổiformat, nhưng **không phải fullpass hoặc hiệu quảA2 tổng quát**.

Grader mới bắtregression: R4 quảngbá192.168.2.0/24 ra10.6.3.1 và10.6.4.2; mappedOUTpoliciesIR_p5/IR_p6 trảPERMIT. PrefixH2 lanqua nhiều phiên eBGP khác; không dùng kiểmtraRIBnhận đơnlẻ để suy exportđúng. Model dùng mapđangimport làmexport nhưng các map ởR4 chưa códenyH2. Trong khi đó R2 vẫnoriginatenetworkH3 khôngconnected, gây2bất đồng retained: `R2:prefix:192.168.3.0/24` và `traffic:0:reachability` (labpass/BFfail). Guardv5 vẫnE; không chọn bênpass hoặc xóa networkđểsửa snapshot.

Verdict cuối candidate mới **environment_error**, labfail, exportfail; sourcegrader/schema/model/options và sốliệu cũ khôngđổi. Rootlabevaluation1, generationstage này0, restorepass. Tổng nghiên cứu mới vẫnchỉ1call model; không sinh thêm đểchọn kếtquả. Bộ213unit/contracttests đãpass trước replay; hashplan/sourceđược kiểmtrước ápconfig.

Hướng sửa tiếp đã địnhvị cụthể: bảo toàn hai flow H1/H3 đãpass, sửa no-exportH2 ởcác exportbinding/policy thực sự ởR4(p5/p6), và xử lý coverage của networkH3 tạiR2 ở phiên bản/phạm vi phương pháp mới. Không tựcấm mọi nonconnectednetwork hoặc đểrenderer sửađápán. Trước mộtcall model tiếp theo phải chốt cách phânbiệt lỗi policyđãcó lab/advertisementproof với coverageunsupported; final vẫnE khi mandatorycoveragechưađủ. Chưa mở thêmcall, chưađổi prompt hoặccontroller sau khi xem kếtquả này.

## Sửa tiếp H2 và adaptation coverage theo từng scope — 2026-11-21

Được giao tiếp tục ba bước sau khi đánhgiá probe: sửaH2, kiểm hồi quy, rồi xử lýcoverage riêng. Mỗi bước cóscope/điểmdừng và tốiđa1generation riêng; không mở lại pilot6trajectory hoặc sửagrader/renderer. Đây vẫn là chuỗi devdiagnostic cógiámsát, không phảievaluationA2 đãfreeze banđầu, không dùng để so điểm vớiB1/A1 hoặc cậpnhậtprimary.

### Policy-only H2: model và lab đãđạt

`bgp-observed-export-feedback-v1` chỉ nhận lỗi được corroborate bằng **quảngbáthật phía origin** và testRoutePoliciesOUT gắnđúngNode/RemoteIP/Export_Policy. Nếu profile/reportunsupported, khôngcóadvertisement, policybindingkhôngkhớpIR hoặcAction khácPERMIT thìkhôngeligiblecho model. Lỗi coverage không được giả thành routingfailure. A1vẫnliteralFAIL, B1khôngfeedback; A2nhận2rooterrors tạiR4 thay vì toàn bộ lỗi dây chuyền ở các router nhận.

Lượt sửa mới chỉ chođổi policy definitions/bindings; ASN/peer/activation/originate bấtbiến. [Model result](../../results/bgp-policy-and-coverage-20261121/h2-model-repair.json):7165input/1765outputtoken, API404.870giây. Model khôngthêmfilterH2riêng màđổi exportR4tới10.6.3.1/10.6.4.2 thànhnone, giữimport. Vớiprofiletraditional đãcalibrate, missingexport làdefaultdeny; phạmvi chặnrộnghơnH2 nênphải kiểm toànintent, không tựđánhpass từIRtrace. Scope/IR/precheck/syntaxpass.

[Lab result](../../results/bgp-policy-and-coverage-20261121/h2-lab.json) đãxong: **lab_ping_testerPASS và bgp_export_testerPASS**; H1↔H3/hộitụ vàmọiprefixassertion của lab đềuđạt; H2khôngcònleak. DefaultdenyR4 không làm graderfailchỉvìpeerStatePolicy: grader kiểmEstablished, route readiness vàFIBstable; không đổiassertion đểđạtkếtquả. Giữđúngphạmvi củaintent, không tựđòimọipeer phải exportmọiLAN.

Final vẫnenvironment_error doBFv5originationcoverage và2bất đồngcũ (`R2:prefix:192.168.3.0/24`, `traffic:0:reachability`). Sourcegrading/model/options/schema/renderer/oraclekhôngđổi. Restorepass. Đây làmodelđãsửathànhcông phầnchức nănglab/policy trongmộtca, chưa fullverifiedpass.

### Bước coverage-only: request mới đãkhóa, chưa cókếtquả

Chỉ đủđiềukiện khi syntax/scope/lab/export đềuPASS, BF chỉcóknownoriginationcoverageexception; parser/timeout/outage hoặcunsupported khác phải dừng. `bgp-origination-coverage-advisory-v1` nêu**unverified_coverage**, khôngnói statement làFRRsai. Model tựchọncfg tươngđương trongphạmvi verifiercalibrates, chỉđượcđổi cácoriginatearrays; toànpolicy/peer/ASN/base đãđạt giữnguyên. Signature kiểm bấtbiến; không overwrite các quyếtđịnh khác đểcứu model.

`runs/bgp-coverage-repair-20261121-01`: trần1generation,7194inputtokens preflight, model4B/digest/context12288/output3072/options cũ. Giữhistory2: initialpublicmessages +2cặpthửgầnnhất, không cắtpublicinput vàkhôngđổi budget. Nếu modelgiữnguyênfeaturesunsupported thì vẫnE. Nếu BFPASS thì vẫn chờlab; chỉ đủmọi mandatorytool vàkhôngbấtđồng mới fullpass. Không xóa networkstatement trongsnapshot, không dùnglabresult điền vàoBF hoặcchọncôngcụcó lợi. Originalcandidate vàhồsơguardv5 vẫn giữtạichỗ.

Rootlauncher cho candidatecoverage (chỉ mở khi precheck/syntax/**BF thật**PASS vàscopehợp lệ) là `bash ops/run_bgp_coverage_probe_lab.sh`; khônggeneration, cóhash/log/restore vàrefusereplayattemptđãstarted. Tổng234unit/contracttests pass; không coi các tests đó thay fresh-host hoặcfullpipelinevalidation.

## Đóng chuỗi sửa: kết quả cuối và phạm vi kết luận

### Giữ nguyên cả kết quả âm và regression

| Bước | Kết quả quan sát | Quyết định |
|---|---|---|
| Initial BGP02–A2 đã lưu | Lab fail, BF coverage error | Giữ nguyên trong pilot cũ |
| Public-feedback diagnostic | H1↔H3/convergence pass nhưng leak H2 | Tiếp tục từ IR này để sửa policy |
| Policy-only H2 diagnostic | Lab và export pass; BF coverage error | Giữ làm parent hợp lệ theo scope |
| Full-IR coverage proposal | Model bỏ network H3 ở R2 nhưng bật lại export R4; BF fail, scope fail | Bác toàn bộ proposal, giữ raw output; không chạy lab, không ghép trường tốt |
| Device-ID origin update | Model tự chọn originate arrays; client giữ nguyên các trường khác theo contract | Full grader pass; 0 disagreement; restore pass |

Ở bước cuối, output contract đổi thành `bgp-origin-update-v1`: model trả update theo device ID, không viết lại toàn IR. Source là parent H2 đã pass lab, không lấy policy từ reference hoặc ghép với originate của proposal bị bác. `bgp_origin_update.apply` không nhận topology/intent/oracle, chỉ áp literal array model trả. Test cho prefix sai chứng minh applier giữ nguyên lựa chọn sai hoặc bác schema, không suy đáp án. Root launcher kiểm raw response = update và parent + update = materialized IR trước grading.

Raw update gồm 6 object; chỉ R2 đổi thực chất: originate không còn `192.168.3.0/24`. Đây là **model tự đổi candidate**, không phải grader xóa statement hoặc thay kết quả Batfish bằng lab. Nonconnected origination vẫn là giới hạn được giữ trong guard v5 và các reproducer cũ. Không tắt import-check, không sửa engine, không bỏ assertion. Candidate mới nằm trong phạm vi đã kiểm chứng nên guard không còn phát sinh lỗi; mọi query và mandatory tool vẫn chạy.

### Kết quả và chi phí

- Update cuối: raw update schema valid, materialized IR valid, rendered FRR syntax pass, Batfish pass, lab pass, export pass. Không gọi đó là raw FRR do model tự viết đúng.
- Lượt update cuối dùng **2975 input / 284 output token**, API **22.213 giây**; model/digest/context12288/output cap3072/options giữ nguyên. Prompt/schema đã đổi để thể hiện output contract mới, nên không dùng chênh lệch tốc độ này làm benchmark hiệu năng model.
- Chuỗi gồm 1 initial đã nằm trong pilot cũ + 4 generation diagnostic sau đó (có 1 proposal bị bác). Các diagnostic mới tổng **22472 input / 5566 output token**, API **1235.301 giây**; không cộng lại initial vào chi phí mới hoặc nhập vào primary.
- Có **245 unit/contract tests pass**. Lab thật là evidence riêng, không suy full pass từ các test. Final có 181 check thuộc 5 tool/report, không phải 181 bài toán độc lập.
- Không tính bootstrap CI hoặc repair gain tổng quát từ một ca. Cần controller/contract chung trước khi chạy đối chứng 8 dev; schema A1/A2 phải giống và không được tiết lộ lỗi có cấu trúc cho A1 qua scope mask động.

### Demo evidence chỉ đọc

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
python3 scripts/demo_bgp02_fullpass.py
```

Lệnh xác minh hash, sự tồn tại của mọi evidence được dùng, đủ tool/check pass và literal materialization, rồi in chuỗi trước/sau. Không gọi Ollama/Docker/sudo/lab, không sinh lại cấu hình; không thay fresh-host hoặc live-intent demo. Các launcher có marker đã hoàn tất không chạy lại tự động. Nếu muốn re-evaluate hoặc demo lab từ môi trường khác phải dùng run riêng và ghi rõ lý do.

### Nghiệm thu ba cột và việc tiếp theo

| Phần | Chức năng triển khai | Tính đúng công cụ kiểm chứng | Hiệu quả model đo được |
|---|---|---|---|
| Public/observed/coverage feedback | Có module và source-hashed one-call probes, A1 literal FAIL/B1 không feedback | Positive/negative/replay và guard tests; không nhận outage/parser thành coverage advisory | Một chuỗi dev sửa được H1/H3 rồi H2; có regression và scope failure được giữ |
| Origin update contract | Copy parent, chỉ áp literal model arrays theo ID | Không tự chọn prefix; raw model update/materialization được đối chiếu trước lab | Candidate cuối full pass trên một ca BGP02 |
| Full grading | Giữ nguyên syntax/scope/BF/lab/export | Hash 5 grader chính không đổi, 181 check pass, 0 disagreement, restore pass | Chưa có đối chứng phương pháp mới hoặc bằng chứng tổng quát |
| Bộ nộp | Code, proof và demo evidence đã có | Fresh-host và live-intent/video chưa nghiệm thu | Chưa sẵn sàng nộp toàn đồ án |

[Inventory chuẩn bị đối chứng8dev](../../results/bgp-policy-and-coverage-20261121/dev-comparison-preparation.json) có đủ 8 ca, B1/A1/A2, 3 repeat = 72 trajectory theo proposal. **Chưa launchable**: scripts hiện tại là diagnostic gắn với ca; phải tích hợp controller chung và repair contract cố định/công bằng trước generation, chốt eligibility/stagnation/coverage và calibration phù hợp. Không mở eval hoặc chọn/freeze dựa trên một ca đã xem. Nếu re-evaluate24ca đã xem phải giữ riêng run/phiên bản, không chọn kết quả đẹp nhất. B0 và 6–8B/Việt–Anh giữ phạm vi nghiệm thu trước, không tự bổ sung cam kết từ DOCX cũ.

### Gói evidence để bàn giao

[Receipt và SHA256](../../results/bgp-policy-and-coverage-20261121/bundle-receipt.json) ghi archive local `runs/bgp02-fullpass-evidence-20261122-01.tar.gz` (khoảng153KiB), gồm205artifact + các resultsummary được chọn. Không chứa weights/venv, toàn bộruns hoặc prompt giao việc Codex. Archive nằm ngoài Git; Git chỉ giữ code/proof/receipt nhỏ.

Đã giải nén vào một thư mục tạm độc lập, chỉ copy reader stdlib, rồi chạy demo thành công. Đây là **kiểm tra tính di chuyển của evidence**, không phải fresh-host reproduction của Ollama/Batfish/lab. Giữ bundle theo receipt hoặc các raw artifact gốc để demo offline có thể đối chiếu hash; clone chỉ có code không tạo lại bằng chứng cũ.


## Controller object-update cố định — 2026-11-22

Đã triển khai `bgp-object-controller-v1` và `bgp-object-update-v1`, opt-in,
không đổi pipeline/grader cũ. Repair schema cố định theo tập thiết bị công khai,
không đổi theo lỗi hoặc mode. Model có thể trả complete device objects theo ID,
thay toàn bộ policy array hoặc complete replacement. Client chỉ áp literal
updates; không có topology/intent/oracle/reference trong applier. Không tự sửa
ASN/peer/originate/policy. Với parent không hợp lệ, model phải trả replacement.

A1 chỉ nhận literal `FAIL` ở các lượt feedback; A2 nhận lỗi có cấu trúc qua
feedback hiện có. Cả hai nhận cùng instruction/schema và current materialized
plan, history tối đa hai lần thử. Coverage/outage đều dừng environment_error;
không điều chỉnh schema để hướng A1 tới trường lỗi. Version này chưa tự động
thực hiện chuỗi advisory có giám sát đã giúp BGP02 pass. Nếu coverage vẫn xuất
hiện thì giữ E, không mặc định coi model sửa coverage thành công.

Runner mới lưu payload/raw response/IR/config/evaluation/token/time/hash,
kiểm context trước mọi call và model digest/context sau call. Dừng khi pass,
E, semantic cycle hoặc đủ 5 repairs. Checkpoint đánh dấu inflight trước mỗi
control/call; lượt gián đoạn cần audit, không tự sinh lại. Lock rejection không
cleanup; bước đã giữ lock có restore trong finally. Mỗi phiên tối đa hai calls.

Kiểm chứng offline: **108 BGP unit/contract tests pass**, gồm 9 tests mới.
Cả 10 control (2 positive, wrong-ASN, self-neighbor, missing-peer,
missing-originate, leak, unattached, inverted-decision, sender-allow/receiver-deny)
qua object-update rồi renderer cho config byte-exact với fixture cũ. Đây là
kiểm chứng literal materialization, không thay calibration lab mới.
[Offline controls](../../results/bgp-object-controller-20261122/offline-controls.json).

Manifest/preflight tại `runs/bgp-object-study-20261122-01`; cả hai initial fit
context. Không có model generation hoặc lab evaluation mới. Phạm vi adapter
hiện tại **2 BGP dev × 3 modes × 3 repeats = 18 prospective trajectories**;
chưa là đủ 8 dev/72 trajectories và chưa chọn/freeze phương pháp toàn đồ án.
Các nhóm static/OSPF/path vẫn cần tích hợp/đối chứng trước bước đó. Không trộn
18 trajectory dự kiến với 6 trajectory pilot đã đóng hoặc primary.

### Bước Terminal cần chạy tiếp

Chỉ calibration, không gọi Qwen:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_object_study.sh calibrate
```

Launcher đã kiểm tra shell, manifest/hash và context offline. Sudo hiện cần
mật khẩu nên chưa chạy phần root. Log nằm ở `terminal-calibrate-*.log` trong
run; `state.json` có từng control/result và restore. Chỉ khi cả 10 calibration
đúng kỳ vọng mới đủ điều kiện generation; không chạy lại campaign đã đóng.
Sau khi kiểm tra calibration có thể chạy `bash ops/run_bgp_object_study.sh run`
cho tối đa hai calls, hoặc `resume` để bỏ STOP và tiếp tục checkpoint.

Dừng và kiểm tra trước tắt máy:

```bash
bash ops/run_bgp_object_study.sh stop
bash ops/run_bgp_object_study.sh status
```

Chờ `safe_to_power_off: True`; stop không hủy ngang call đang sinh/evaluate.
Sau mở máy: `bash ops/run_bgp_object_study.sh resume`. Lượt inflight do mất điện
sẽ bị từ chối tự retry và cần audit. Không xóa marker để chạy lại mù.

### Calibration object-controller đã đạt

Đã đọc state và toàn bộ10 result:2positive pass,8negative fail đúng kỳ vọng;0disagreement,restorepass,0modelcalls. [Summary/hash](../../results/bgp-object-controller-20261122/calibration.json). Sender-allow/receiver-deny bị bắt là fail; không dùng RIB nhận vắng prefix làm bằng chứng no-export. Đây là calibration, chưa có hiệu quả model của controller mới. Launcher run/resume nay khởi động loopback Ollama nếu cần. Bước tiếp là `bash ops/run_bgp_object_study.sh run`, tối đa2calls/phiên; không chạy lại calibration.


### Đầu session object-controller: coverage dừng trước repair

Hai calls quan sát BGP01/B1/0 và BGP01/A1/0: syntax/scope PASS,
lab FAIL, Batfish environment_error(bgp_origination_coverage), export PASS;
0disagreement, restorePASS,0repair. Messages/options và semantic candidate hash
trùng nhau; raw envelope hash khác không chứng minh quyết định mạng khác.
Coverage cụ thể: R2 originate192.168.2.0/24 không exact-connected trong public
base. Không coi statement này sai FRR; guardv5 giữ nguyên. Lỗi native độc lập:
20labfindings, export mọi peer đềunone trong profiledefaultdeny; R2 cópeerR5
nhưng R5 thiếupeerđốixứng. Lab prefix/reachability/convergence không đạt.
Export tester pass ở đây không thay bằng chứng toàn bộ intent.

[Review có hash/tool/metrics](../../results/bgp-object-controller-20261122/first-session-review.json).
Chính sách dừng mọi E của version1 khiến contract repair mới chưa được sử dụng.
Calibration10control đạt không chứng minh controller có thể sửa case ngoài
coverage. Khuyến nghị không chạy tiếp mù các initial giống nhau. Run gốc giữ
nguyên frozen policy/verdict, không đánh lại E thànhfail hay tái mở A1 terminal.

Bước thiết kế tiếp cần version/output mới: phân biệt coverage đã biết với outage,
cho phép agent nhận literalFAIL/structuredFAIL từ các lỗi candidate đã được
chứng minh dù aggregate cònE. Giữ cùngschema ở A1/A2; chỉ lỗi coverage không
đủ điều kiện repair theo nhánh này. Chốt eligibility bằng controls mixed
coverage+candidatefail, coverage-only và outage/parser trước call; không tự
xóa originate hoặc bỏguard. Chưa triển khai/launch version đó trong lần review.


## Eligibility mixed coverage v2 — 2026-11-22

Đã triển khai `bgp-object-mixed-coverage-v2` trong module riêng; không sửa các
source đã hash của run object-v1 hoặc grader. Continuation chỉ được phép khi
aggregate E, đủ5tool, syntax/scopePASS, khôngdisagreement; BF có duy nhất known
origination-coverage exception với artifact hiện hữu; không unsupported/env
khác. Cần ít nhất một native lab/export FAIL khớp failed check và evidence
hiện hữu. Coverage-only, missingtool/evidence, parser/outage hoặc bất đồng dừng.
Không đổi E thànhfail/pass trong result; chỉ dùng view riêng cho stopping.
Stagnation và tốiđa5repairs vẫn áp dụng; budget kết thúc khi cònE vẫn ghiE.

A1/A2 dùng cùng object-update schema, instruction và materialized plan. A1 chỉ
nhậnFAIL. A2 nhận nativeerrors đã chứng minh, không nhận predictionsBF đang
ngoài coverage hoặc advisory giả làm lỗi cấu hình. Không dùng scope mask động.
Model vẫn tự chọn network/policy; applier/renderer/grader không sửa đáp án.

**112 BGP tests PASS**, gồm4tests eligibility mới. Các control tests bao phủ
mixed/coverage-only/khôngevidence/outage/parser/unsupported/disagreement/
missingduplicate tools, B1khôngrepair và schema/feedbackisolation. Replay hai
candidate thật choeligible; repairpreflightA1=6703,A2=7442tokens đều fitcontext12288
với3072outputreserve vàmargin. [Readiness](../../results/bgp-mixed-controller-20261122/readiness.json).

Run riêng `runs/bgp-mixed-study-20261122-01`: diagnostic **một ca BGP01**, một
repeat,3modes; savedinitialB1/A1 được đối chiếu payload/rawIR/renderedconfigs,
A2 chia sẻ savedinitialB1 cùngrequest/candidate. Đây không phải3freshinitial
hoặc mộtđợtđánhgiáđộclập; không nhậpprimary. B1giữE, hai agent có thể sửa;
tốiđa10newrepaircalls tổng,2calls/phiên. Chưa có generation/lab mới. Không reopen
trajectory terminalcũ. Tái dùng10control lab vừa đạt với hashes toàn bộ artifact
trong thư mục evidence; không yêu cầu chạy lại calibration. Old/new manifest
hashcheck đềuPASS. Nguồn run cũ vẫn được giữ tại chỗ vì run mới tham chiếu tới.

### Chạy bước tiếp

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_mixed_study.sh run
```

Rootlab cần mật khẩu sudo; phần chuẩn bị/context/tests/checks đã xong. Launcher
khởi động Ollama loopback, kiểmBFhealth, tốiđa2repaircalls/phiên, lưu payload,
rawresponse,config,verdict,metrics và restore qua engine đã có. Không dùng
launcher object-v1 để tiếp tục phương pháp mới. Log `terminal-*.log`, state và
sessionrestore tại run mới. Giánđoạninflight không tự retry.

Dừng tại boundary: `bash ops/run_bgp_mixed_study.sh stop`. Xác nhận nghỉ an toàn:
`runs/batfish-venv/bin/python ops/bgp_object_study.py status --out runs/bgp-mixed-study-20261122-01`,
chỉ tắt khi `safe_to_power_off: True`. Sau mởmáy dùng
`bash ops/run_bgp_mixed_study.sh resume`; phầninflight cần audit chứ không xóamarker.


### Đóng mixed-coverage diagnostic: cả hai agent stagnated

Đã đọc2rawresponse/payload và dùng applier áp lại literalupdate lên parent:
A1/A2 đều tạo **plan bằng chính xác parent**, không chỉ cùngsemantic hash.
A1trả6deviceobjects, A2trảR2/R5 vàpolicyarray nhưng mọi quyết định giữnguyên.
A2 nhận observed native peererrorsR2/R5 thật; không thêmpeer10.6.7.1 tạiR5.
MessageshashA1/A2 khác, optionshash trùng; không phải request giống nhau.
Không suy do model size hoặc ordering systemmessages là nguyênnhân đã chứngminh.

[Completed summary/artifact hashes](../../results/bgp-mixed-controller-20261122/completed.json):
2newrepaircalls,0decisionchange,0fullpass; syntax/scopePASS,labFAIL,BFcoverageE,
exportPASS,0disagreement. A1/A2 đều terminal `stagnated` sau repair1; B1 giữ
savedinitialE, khôngrepair. Không nội suy repair2–5, không retry hoặc lấy kếtquả
đẹp. RestorePASS. Chi phí **chỉ2calls mới**:14145input/3151outputtoken,
API793.360giây; không cộng3reusedinitialrecords thành3newcalls.

Kết luận: eligibility đã cho model nhậnfeedback và sinhrepair thật, contract
đã áp đúngrawoutput, nhưng chưa cải thiện quyếtđịnh mạng trong diagnostic này.
Nhánhđãkếtthúcâm; `run/resume` không mởlại terminaltrajectory. Không cần chạy
thêm cùnglauncher. Không quảngbá controller này là phươngpháp đãđược chứngminh
tốt hơn; không mở rộng8dev/eval chỉ để tìm pass hoặc nối thêmhướngdẫnprompt.
BGP02fullpass cógiámsát trướcđó vẫn là proof riêng, không thay kếtquả này.

Phần bàn giao còn lại vẫn độc lập với passrate: tổnghợpnộidung/kếtquảâm vào
báocáo/slide, fresh-host acceptance, demo/video và kiểm gói nguồn. Nếu tiếp tục
nghiêncứumodel, cần giảthuyết mới và diagnostic riêng chứ không thay rule dừng
sau khi xem kếtquả. Rawpayload/update/feedback đã giữ trong run/hashsummary để
handoff; không cần gửi toànbộ lịch sử repo.


## Đối chứng 4B/7B object-repair đã hoàn tất — 2026-11-22

Phạm vi định trước: cùng savedinitial BGP01, một repair A1 và một repair A2;
model mới Qwen2.5 7B Q4_K_M đã có local, đối chiếu với hai repair Qwen3 4B
đã lưu. Chỉ đổi model tag trong mỗi request; messages/options/schema khớp hash.
Không thay prompt/seed/context/outputbudget, không tải thêm model hoặc dùng
oracle/reference làm config. Đây là khảo sát hai dòng model và native templates,
không phải thí nghiệm cô lập số tham số hoặc đối chứng8dev/eval.

### Counter revision và bảo toàn output

CallA1 ban đầu bị guard chặn vì HFcounter6703 khác API6693. Source
[Ollama v0.40.16 template.go](https://github.com/ollama/ollama/blob/v0.40.16/template/template.go#L339-L354)
và template pin cho thấy `.System` gom mọi systemmessage bằng hai newline.
Counter text-only mới khớp actual6693. Giữ run01 và error, audit responseA1
ở run02, không sinh lại hoặc chọn output khác. A2 mới dùng counter7432 khớp
API. Tổng vẫn **đúng2candidatecalls7B**, không có warmup generation phụ.
Payload không đổi, count ban đầu còn bảo thủ hơn và cả hai đều vừa budget;
không có bằng chứng input bị cắt. Không suy việc đếm token khớp thành bằng chứng
mọi semantics/template tương đương giữa hai dòng model.

### Kết quả thật

| Method | 4B control | 7B | Kết luận trong diagnostic |
|---|---|---|---|
| A1 | Valid update, plan y nguyên, native labfail/BFcoverageE | Valid update, rendered syntaxPASS, plan bằng chính xác parent; public necessary checksFAIL | Không cải thiện quyết định mạng |
| A2 | Valid update, plan y nguyên, native labfail/BFcoverageE | Output3072, done_reason=length; JSON bị cắt, schemaFAIL | Không materialize/grade phần dở; chưa đạt repair |

7BA1 còn thiếupeerR5→R2 và mọi exportnone. Không cần replay vì config bằng
chính xác parent đã có evidence nativefailure. A2 không nốiđuôi, tăngbudget,
trích đoạn hoặc ghép với parent để cứu JSON. Khả năng đổi quyếtđịnh của A2
không xác định vì chưa có plan hợp lệ; không đánh đồng rawschemaFAIL với
renderedFRRsyntaxFAIL. **0candidate cần newlab**, plan replay đã kiểm hash và
cóentriesrỗng; không cần sudo hoặc chạy rootlauncher. Không có fullpass mới.

Chi phí2calls7B:14125input/5025outputtoken, API965.272giây (~16phút5giây), không
cộng A1retained hai lần. A1API350.171s, A2API615.101s. Không kết luận causal
speedup/slowing từ thời gian này vì model khác, outputlength khác và warmcache
khác. Snapshot thật size5583719627bytes,size_vram2764224593bytes,context12288;
RAM23GiB/RTX2050 4GiB chạy được, không chứng minh peakmemory/hiệu quảmodel.

[Summary/phép so/hash](../../results/bgp-object-7b-paired-20261122/summary.json).
119BGPunit/contracttestsPASS; thêm tests counter, model-only payload và
replaylock/no-opguards. Git staging7paths cũ giữ nguyên. Primary/B0,grader,
reference/oracle và mọi kết quả âm giữ nguyên. Không chạy thêm calls ở đợt này.

### Hướng tiếp theo có căn cứ

Nâng model không giải quyết diagnostic này; không suy mọi6–8B đều kém hoặc
4B không thể sửa bất kỳca nào. Hai bottleneck đo được: copy/no-op và output
replacement quá dài. Nếu mở thử nghiệm khác, ưu tiên contract action/object
ngắn nhưng cho model tự chọn quyết định; hoặc đối chứng outputbudget lớn hơn
với cả4B/7B trong run riêng, kiểm context và chi phí trước. Không chỉ tăngbudget
cho7B rồi so trực tiếp với4B3072. Không tự sinh thêm để tìm pass. Những việc
bàn giao/freshhost/demo vẫn độc lập với nghiên cứu tăng passrate.


## Action contract ngắn: đã triển khai và thử thực tế — 2026-11-22

`bgp-actions-v1` là opt-in atomic transaction theo ID: set_asn, set_originate,
put/remove_peer, set_binding, put/remove_policy. Không substringCLI, không
replacementplan, tốiđa24actions. Applier chỉcopyparent và áp literalvalues;
khôngnhận topology/intent/oracle/reference và không suy peer/ASN/prefix/policy.
FinalIR phải validate; lỗi bấtkỳ không mutateparent. Fullgrader và scopegate
cũ giữ nguyên. Schema dùng publicdevices, không lấy IDmask theo lỗi riêng.

Một diagnosticA2 đã chốt max1call/900s trướcgeneration, dùng savedparentBGP01
và nativefeedback từmixed-v2; model7B/digest/options/context12288/output3072
khôngđổi. Body gọn chỉpublic/topology/base/currentplan/feedback, bỏ historyfullIR
vàschemafullplan cũ mâu thuẫn contract mới. Vì input/outputcontract đãđổi,
không gọi đây là phépso model cókiểmsoát hoặc A2benchmarkchínhthức.

### Kết quả

- Input4223/output653tokens, API96.937s, done_reasonstop. RawactionJSON/schemaPASS,
 13actions; materializedIRvalid; renderedFRRsyntaxPASS. Không gọi rawFRRmodelvalid.
- Khôngcònsaochépnguyênparent: model thêmpeerR5→R2 tại10.6.7.1 và đổi các trường
 khác. Nhưng đổi saiASNR1=65002,R2=65001,R5=65004,R6=65003 so vớipublicfixedASNs.
 RemoteASR2→R5 bịđổi65004, R5→R2=65001 cũngsai. OriginateR1/R2 bịđổi và mọi
 exportbindingvẫnnone, nên necessarychecks cònFAIL.
- ProtocolscopeFAIL với6errors đãlưu; Batfish/lab/export không chạy saugate này.
 Rootreplayprepare đãthửvàbácthực vìscopekhôngPASS. Không bỏlỗiASN, ghép chỉpeer
 đúng vào parent, sửaconfigbằngtay hoặc dùngreference để biến candidate thànhpass.
- **125BGPunit/contracttestsPASS**, gồm6testsaction mới (wrongdecisionpreservation,
 atomicfailure, missingID, unknownpolicy, orderedrules, empty/noop/delete).
 Khôngnewlabmutation, khôngsudo cầnchạy trong đợt này. Stagingcũ giữnguyên.

[Summary/actions/publicscopeerrors/hash](../../results/bgp-actions-20261122/summary.json).
Run `runs/bgp-actions-a2-20261122-01`, newcalls1, fullverifiedpassfalse;
primary/B0/cácpilotâm và grader giữ nguyên. Đợt max1call đãđóng; không retry
đểchọnđápán. So với đợt7Btruncated, bottleneckoutput đãđược xửlý trongcase này,
nhưng semanticrepairchưađạt và córegression. Không suy giảmoutputtoken là chứngminh
chấtlượngroutinghoặcspeedup tổngquát vìcontract/input/output đềuđổi.

Bước tiếp nếu nghiêncứu mới: tập trung bảo toàn public invariants và phản hồi
scopeerrors cóđịnhvị, thayvìnângmodel hoặc tăngbudget mù. Validator cóthể bác
quyếtđịnh vi phạmpublicconstraints nhưng không tựđiềngiátrịđúng; A1/A2 phải
cùngcontract/guard nếuđốichứng. Không tựnối thêmcall saukhi xemkếtquả max1 này.
Bộ nộp/demo/freshhost vẫn có thể hoànthiện với kếtquảâm và proofBGP02 riêng.


## Public transaction guard và sửa theo feedback — 2026-11-22

Đã thêm `bgp-action-public-guard-v1`: materialize transaction trên bản copy,
kiểm public necessary conditions, chỉ trả candidate khi guard pass. Transaction
sai bị bác toàn bộ, không ghi vào parent và không lấy riêng action tốt.
Unsupported profile dừng lỗi môi trường. Guard không thay full grader: fixture
leak/inverted-policy vẫn cần Batfish/lab/export. Guard pass không là full pass.

Có 130 BGP unit/contract tests pass, gồm 5 tests guard mới. Audit 10 fixture
calibration xác nhận hai positive qua guard, sai ASN/self-neighbor/missing-peer/
missing-originate bị bác; các lỗi ngoài necessary subset vẫn để mandatory tools
phát hiện. [Audit controls](../../results/bgp-action-guard-20261122/offline-controls.json).
Không chạy lại native calibration hoặc đổi logic chấm.

### Model đã sửa được một phần đề xuất

Một call A2 nhận transaction bị bác và feedback public có định vị, áp replacement
lên parent trước transaction lỗi. Không áp lên staged candidate bị bác. Model,
digest, options, context12288/output3072 giữ nguyên; schema action không thay
đổi theo lỗi. Body và instruction về transaction rejection là phương pháp mới,
không coi đây là đối chứng A1/A2 benchmark. A1 nếu dùng vẫn chỉ nhận FAIL; A2
nhận public expected/observed, không có oracle/reference trong payload.

Sau call (5380 input/653 output, API106.072s), model đã sửa 4 device ASN và
2 remote ASN trong transaction đề xuất. Necessary errors giảm **9 xuống3**;
chỉ còn all_export_blocked cho ba LAN bắt buộc. Đây là sửa được trường trong
đề xuất bị bác trước đó, không phải đã commit cấu hình hoặc chứng minh phiên
BGP Established trên lab. Originate chưa được nghiệm thu; nonconnected form
vẫn là coverage warning, không tự biến thành invalid FRR.

Tiếp đó đã đóng băng continuation tối đa2 call, cùng contract/guard/model/options,
chỉ cập nhật rejected transaction và feedback guard thực. Call đầu dùng
5036 input/719 output, API102.618s; materialized semantic candidate y nguyên.
Controller dừng `stagnated`, **không chạy call thứ hai**, không nội suy vòng chưa
sinh. Parent gốc bất biến; cả hai transaction mới đều bị bác vì export vẫn none.

Tổng mới giai đoạn này: **2 calls,10416 input/1372 output, API208.690s**;
0 accepted transaction,0 native lab evaluation,0 full pass. Không cần chạy root
launcher cho candidate bị guard bác. [Summary/cost/hashes](../../results/bgp-action-guard-20261122/summary.json).
Run riêng: `runs/bgp-action-guard-repair-20261122-01` và
`runs/bgp-guard-continuation-20261122-01`. Không reopen run cũ hoặc đổi verdict.

### Nghiệm thu riêng ba cột

| Phần | Đã triển khai chức năng | Đã kiểm chứng tính đúng công cụ | Hiệu quả model đo được |
|---|---|---|---|
| Atomic public guard | Có, bác toàn transaction và giữ parent | 5 tests mới và audit10fixture, không tự sửa giá trị | Sửa được 6 public parameter violations trong đề xuất |
| Guard-feedback continuation | Có, max2 và semantic-cycle stop | Quan sát thật dừng sau1 continuation call khi candidate lặp | Chưa sửa export, không có transaction được nhận |
| Full grading | Giữ nguyên source/gates | Không nạp candidate guard-fail vào lab | Chưa có full pass mới; proof BGP02 trước vẫn riêng |

Kết quả không chứng minh đã sửa toàn định tuyến hoặc 7B tốt hơn tổng quát.
Không tăng budget/đổi prompt tiếp trong nhánh đã dừng. Vấn đề còn mở được định vị
ở lựa chọn export; feedback global hiện cho object IDs lặp giữa device, nên có
thể nghiên cứu bổ sung witness binding theo device/peer/direction từ chính
candidate trong một phương pháp mới, không suy đáp án hay ghép action tự động.
Đó mới là giả thuyết cần kiểm chứng, chưa chứng minh là nguyên nhân model lặp.
Các việc bàn giao/fresh-host/demo không phụ thuộc việc mọi model phải pass.


## Export witness có tọa độ: diagnostic đã hoàn tất — 2026-11-22

Thêm `bgp-export-binding-witness-v1`. A2 nhận từng binding kèm device, peerID,
peerIPv4, direction, boundpolicy và action/matchedrule cho từng requiredprefix.
Chỉ từ candidateIR và exact-prefix policy semantics trong profile đã hiệu chuẩn;
không tự chọn policy, không sửa config và không gọi đây là advertised-routes.
Report phải tái tạo đúng từ chính candidate trước khi build witness; stale
report bị bác. A1 vẫn literalFAIL, B1 khôngfeedback, schema không đổi theo mode.
133BGPunit/contracttestsPASS, trong đó3tests mới cho qualification/provenance,
stale-candidate rejection và feedback isolation.

Một call A2 giới hạn trướcgeneration, cùng7B/digest/options/context12288/output3072,
chỉ bổ sung witness vào feedback. Input6666/output762token, API121.584s.
Rawaction schemaPASS nhưng tất cả **14/14 exportbindings vẫnnone**. Necessary
errors vẫn3all_export_blocked; transaction bị bác toàn bộ. Model sửa originateR1
về192.168.1.0/24 trong đề xuất, nên không nói toàncandidate y nguyên; thayđổi
này chưa được lab/Batfish nghiệmthu. Không lấy riêng action đó ghépparent.
0acceptedtransaction,0newlab,0fullpass. Đợt max1call đãđóng, không tăngbudget hoặc
sinhthêm đểchọn đápán. [Summary/hash/cost](../../results/bgp-export-witness-20261122/summary.json).

### Reproducer và handoff ngắn

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
runs/batfish-venv/bin/python scripts/reproduce_bgp_export_block.py
```

Đã chạy thành công: xác nhận rawresponse=actions, applyliteral, tái tạo public
report bằng savedreport, in14activebindings/14unattachedexports/3failures.
Khôngmodel,Docker,sudo hoặc labmutation. Raw input/output/feedback tại
`runs/bgp-export-witness-20261122-01/{request,raw-response,actions,guard}.json`;
parent và hashes trongplan.json, digestmodel7B pin trongmetadata nguồn.

Expected: model tự chọn policy/binding để đáp ứng publicconstraints, đủmọitool
mới được fullpass. Observed: witness nêu rõ none→deny nhưng model vẫnnone.
Đã kiểm contractobject→action, atomicguard/publicASNfeedback và witness;
outputlength đã hếttruncated, ASN lỗiđềxuất đã giảm nhưng export chưa sửa.
Grader/renderer/B0/primary/oracle/reference giữ nguyên. Không yêu cầu công cụ
khác chạy lại calibration hoặc toàn lịch sử. Nguyên nhân model lặp vẫn là
câu hỏi mở, không khẳng định chỉ do sốtham số hoặc feedback thiếutọađộ.
Nếu đổi sang representation policy trực tiếp trong nghiêncứu sau, phải giữ
model tự chọn permit/deny và freeze contract/controls trước call; không tự gắn
allowall vào candidate. Không tiếp tục nối hướng dẫnFRR trong nhánh đãđóng.


## Inline permit/deny: có tiến bộ model, chờ full lab — 2026-11-22

Đã triển khai `bgp-inline-policy-actions-v1`: model chọn orderedrules/default
permit hoặc deny trực tiếp cho từng peer/direction. Compiler đặt tên nội bộ và
chia sẻ policy có quyết định giống nhau, không chọn policy thay model. put_peer
phải có đủ địa chỉ/ASN/activation và import/export decisions. set_peer_policy
không tạo peer thiếu. Schema cố định, không thu hẹp theo lỗi; chưa đối chứng
B1/A1/A2 phiên bản này nên không promote hoặc cập nhật primary.

### Controls trước generation và sửa adapter có version

10 control lịch sử qua compiler cho cấu hình byte-exact; explicitdeny qua FRR
syntaxPASS nhưng BatfishFAIL đúng kỳ vọng. Tests chứng minh deny sai/ruleorder/
ASN sai được giữ, không điền peer thiếu. Một call7BA2 tạo13export policy permit,
rawJSONschemaPASS nhưng compiler-v1 bị giới hạn8globalpolicies. Giữ nguyên run
và lỗi adapter, không gọi đó là lỗi cú pháp FRR hay không có thay đổi model.

Compiler-v2 chỉ fold policy có mọi rule action bằng default, sau khi validate
prefix. Đây là đồng nhất hàm quyết định trên mọi prefix, không chuyển deny sang
permit hay lấy đáp án từ intent. Kiểm chứng raw→compiled cho13bindings trên
mọi listedprefix và complementclass; không đổi ASN/peer/originate. Cùng raw
output được materialize lại riêng, không generation mới. Exporterrors hết;
publicguard còn thiếupeerR5→R2.

Call sửa peer từ **toàn bộ failed candidate** thêm peer nhưng dùng nhầm IP
10.6.2.1. Không nhận candidate hoặc áp lab, không ghép field đẹp. Call tiếp có
qualifiedpublicpeerfeedback vẫn chỉ sửa policy và tạo policy thứ9. Giới hạn8
lại là adaptercapacity, không tự cắt policy để ép pass.

Compiler-v3 hỗ trợ64globalpolicies, tốiđa8policy được tham chiếu trên mỗi router
(benchmark dev hiện có tốiđa3peer/router). Mọi policy, kể cả không được tham
chiếu, vẫn validate. Với global>8 chỉ emit những policy router đó dùng; base,
peer, ASN, originate và orderedrules giữnguyên. Global<=8 dùng emitter cũ
byte-exact. Public audit v3 chỉ thay validator capacity; source của hàm audit
byte-identical với audit cũ. Full syntax/BF/lab/export grader **không sửa**.

Calibrationv3:10control cũ không đổi config/guard (trừ version); global9positive
syntax/BF PASS, global10deny syntaxPASS/BF FAIL. Phần bỏ unreferenced definitions
không được dùng để che prefix sai hoặc undefinedpolicy; tests giữ checks này.
[Controls](../../runs/bgp-inline-capacity-controls-20261122-01/summary.json).
Re-materializationv2/v3 là re-evaluation cùng output với deltaadapter riêng,
0modelcalls; giữ cả verdict/lỗi cũ, không chọn run đẹp để thay primary.

### Sửa field riêng và trạng thái cuối

`bgp-inline-policy-actions-v2` thêm set_peer_address luôn có trong schema, chỉ
thay literal address model chọn, giữ nguyên ASN/activation/import/export. Không
tự tạo peer hoặc tự suy IP. Wrongaddress cũng được giữ để guard bắt. Một call
cuối, giữ7B/digest/context12288/output3072/options, trả đúng
R5/R2.address=10.6.7.1 (69outputtoken, API20.779s). Không chỉnh IP bằng client.

Candidate cuối: rawwire/schema PASS, IRmaterialization PASS, publicguard PASS,
FRRsyntax PASS, protocolscope PASS. Batfish vẫn environment_error do
`R2 network192.168.2.0/24` nonconnected, đồng thời có8predictedfailures
(prefixH3/H2 và traffic). Không chọn kết quả thuận lợi hoặc coi guardPASS là
fullpass. Lab/export chưa chạy. 148BGPunit/contracttests PASS, không thay test
cho nativeproof. Tổng4calls nghiên cứu mới:18052input/2849outputtoken,
API450.216s; không cộng re-materialization vào modelcalls. Đây là chuỗi dev
có điều chỉnh contract/compiler/source-policy, không phải trajectory A2 đãfreeze
hoặc chứng minh 7B tốt hơn4B. Source của5grader chính vẫn khớp proof trước.

[Summary/modelcalls/hashes/giới hạn](../../results/bgp-inline-policy-20261122/summary.json).
Publicmode và rawIR cũ, primary288/216, B0, oracle/reference giữ nguyên. Staging
7paths của người dùng không đổi. Chưa sẵn sàng nộp hoặc kết luận toàn BGPđãxong.

### Full grader cần Terminal root

Đã chuẩn bị đúng1candidate, đối chiếu rawoutput→literalfieldedit→IR→FRR,
freeze source/config/grader/compiler. Không generation, không chạy lại campaign:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_inline_lab.sh
```

Sudo hiện cần mật khẩu nên chưa thể chạy phần này trong agent. Plan/log/state/
restore tại `runs/bgp-inline-full-lab-20261122-01`. Launcher đã bashcheck và
hashcheck. Giữ nguyên mọi assertion và disagreement, restore trong finally;
lockrejection không cleanup. Interrupted inflight cần audit, không tự retry.
Sau lab phân biệt lỗi import/route thật với coverage/BF-lab disagreement rồi
mới quyết định sửa tiếp; không suy fullpass từ compiler hoặc prefixpolicytrace.


## Full lab inline: peering đã đạt, import H3 còn sai — 2026-11-22

Đã đọc state/result/evidence của root replay tại
`runs/bgp-inline-full-lab-20261122-01/session-1795339746326216576/A2`.
Syntax/scopePASS; cả14directedBGPsessions Established, stablekernelFIBtrue;
protocol_readyfalse/timeout. Lab còn6errors: convergence và5router thiếu
192.168.3.0/24. H1→H2 directed delivery/roundtrip pass. Không gọi convergence
fail là phiên BGP chưa lên hoặc FIB bất ổn. RestorePASS, khônginflight.

Batfish giữ coverageE của R2network192.168.2.0/24 và2disagreement:
R2:prefix192.168.2.0/24, traffic0reachability (labpass/BFfail).
ExporttesterPASS ở BGP01 là **notapplicable** vì deny_export_hosts rỗng,
không phải bằng chứng quảngbá mọi prefix đều đúng. Không xóa bất đồng hoặc
chọn tool thuận lợi. Status tổng vẫnE; khôngfullpass.

### Import-cut có evidence và lượt sửa model

IR hiện tại có p2 tạiR1←R6 và p7 tạiR5←R6 denyH3. H3 chỉdeclaredorigin tạiR6
và exactconnected trong publictopology; cả2session haiđầu Established, origin
exportIRpermit. NativeRIB ởhai receiver thiếuH3; BF cũngfail đúngprefix đó,
không thuộc2disagreement đang giữ. `bgp-native-prefix-import-cut-v1` chỉ build
witness khi cácđiềukiện này và evidencefiles đều đạt; outage/parser, thiếufile,
targetdisputed hoặc peerActive bị bác. Không gọi IRtrace là advertised-routes
hoặc testRoutePolicies đo thật. 3tests mới, **151BGPtestsPASS**.

Đã chạy1A2repair từ toàn bộ native-tested parent, cùng7B/settings/contract:
4209input/1630outputtoken, API240.414s. JSON hợp lệ, guard/syntax/scopepass
nhưng **plan bằng chính xác parent**, khôngđổi networkdecision. Nativeprefix
feedback đãgửi; không phải requestcũ hoặc lỗiapplier. Không replaylab output
này, không mở lại candidate cũ để chọn kếtquả. Lượtnghiêncứu max1call đãđóngâm.
Run riêng `runs/bgp-native-import-repair-20261122-01`; không cậpnhật primary.

### Ba counterfactual do người triển khai tạo, không phải model

Giữ nguyên toàn bộ modeloutput gốc và grader. Chỉ tạo controls riêng tại
`runs/bgp-import-causal-controls-20261122-01`, cùngoracle cốđịnh; không tải lên
payloadmodel, không dùng để tính agentpass hoặc rescuecandidate.

| Control | Thay đổi có chủ ý | Batfish offline |
|---|---|---|
| import_only | Cho phép H3 ở2importrule phía nhận, giữstatementR2 | E; hết5lỗiH3, còncoverage/H2/traffic0 |
| coverage_adaptation_only | Chỉ bỏstatementR2 ngoài coverage trong control | FAIL; hếtcoverage, còn5lỗiH3 |
| both | Kết hợp2biến trên | PASS, không cònfailedproperty |

Cả3FRRsyntaxPASS. Không tắtimportcheck, sửaengine/snapshot, thayassertion hoặc
điền BF bằng kếtquảlab. Bỏstatement trong **control** là thao tác chẩn đoán
coverage, không kếtluận statement saiFRR hoặc modelđãchọn bỏnó. Controlboth
mới đạtBFoffline, không fullnativepass và không modelselfrepair.

[Review/metrics/hash/controls](../../results/bgp-inline-native-review-20261122/summary.json).
Không cần user chạy lại oldlab hoặc rootlauncherimport (chưaprepare vì model
no-op). Repo/test/handoff vẫn tiếntriển; không lấy kếtquảâm làm blocked đồán
vĩnhviễn hoặc tựđặt yêu cầu mọi model/case phảipass. Nếu tiếp tục nghiêncứu,
cần giảthuyết mới về granularity sửa rule/import, không thêm lời nhắcFRR rồi
resample đếnkhiđẹp. Các việc freshhost/bộ nộp/demo vẫn độc lập.


## Rule-edit: model sửa đúng hai import H3 — 2026-11-24

Đã kiểm tra môi trường hiện tại: Ollama0.40.16 trả đúng tag/digest7B đã pin;
không có model loaded trước call. Batfish query health hiện tại đạt. Không suy
trạng thái hiện tại từ observation22/11. Staging7paths của người dùng giữ nguyên.

`bgp-inline-policy-actions-v3` thêm `set_peer_prefix_action`: model chọn thiết bị,
peer, import/export, prefix và permit/deny. Chỉ sửa first matching exact-prefix
rule đã tồn tại, không tạo peer/rule thiếu. Policy dùng chung được tách theo
quyết định model cho đúng peer; các peer khác và chiều còn lại không bị đổi.
4tests mới kiểm shared-policy isolation, sai deny được giữ, missing rule/peer
bị bác và first-match semantics. Toàn bộ155BGPunit/contracttestsPASS.

Trước call, control rule-edit tạo IR/config byte-exact với control import-only
đã chấm22/11. Control không được đưa vào model payload. Request dùng native
import witness cũ đã source-hash-verified; system prompt v3 nói rõ source là
failed attempt, không phải ràng buộc thêm. Vì cả contract/prompt thay đổi, không
quy kết cải thiện chỉ do granularity và không gọi đây là so sánh A1/A2 đãfreeze.
Mọi operation vẫn có trong schema, không mask theo error category.

### Kết quả model thật

Đúng1call7B Q4_K_M, cùng digest/options/context12288/outputcap3072:
4208input/156outputtokens, API36.565s. Rawresponse trả hai action:
R5/R6.import prefix192.168.3.0/24→permit và R1/R6.import cùngprefix→permit.
Client chỉ áp literal action; không tự gắn allowall hoặc chọn permit thaymodel.
Các trường khác giữ nguyên theo contract; không overwrite response cũ.

Rawwire/schemaPASS, materializationPASS, publicguardPASS, FRRsyntaxPASS,
protocolscopePASS. **Cả5query prefixH3 trênBF chuyểnfail→pass**. BF tổng vẫnE:
known originationcoverageR2network192.168.2.0/24, prefixR2H2/traffic0reachability/
path predictedfail còn nguyên. Không lấy BFH3pass thành fullintentpass hoặc chọn
lab/BF thuận lợi. Full lab/export candidate mới chưa chạy.

Config model cuối byte-exact với import-only manualcontrol; đây là đối chiếu
sau generation, không đọc control để chọn output hoặc tính control thành model.
Model đã tự chọn đúng hai action, nhưng proof hiện chỉ đủ cho partial repair
trên1devcase. Không cập nhật primary288/216/B0 hoặc promote method/model mới.
5grader chính có hash không đổi. [Summary/raw actions/hashes](../../results/bgp-rule-repair-20261124/summary.json).

### Lệnh full lab đã chuẩn bị

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_rule_lab.sh
```

Run mới `runs/bgp-rule-full-lab-20261124-01` chỉ1candidate,0generation. Đã xác
nhận rawmodel→literal ruleedit→IR→FRR cùng source/compiler/grader hashes;
launcher bashcheck vàplancheck đạt. Sudo hiện cần mật khẩu nên cần Terminal
người dùng. Không chạy lại launcher22/11. Có log/state/restore, inflight không
tự retry, lockrejection không cleanup. Sau lab mới xét native regression và
knowncoverage adaptation; hiện chưa fullpass hay sẵn sàng nộp.


## Rule-edit đã được xác nhận native; coverage adaptation chưa tiến bộ — 2026-11-24

User đã chạy `ops/run_bgp_rule_lab.sh`. Đã đọc result và state tại
`runs/bgp-rule-full-lab-20261124-01/session-1795474470675671846/A2`:
syntax/scope/lab PASS, không còn nativeerror; cả5prefixH3checks PASS,
restorePASS, khônginflight. Đây là nativeconfirmation của hai rule do model
chọn, không suy từ unit/control. BGP01 không có no-exportassertions nên
exporttesterPASS làn/a, không gọi đó là đo thànhcôngmọiadvertisement.

Batfish còn knownoriginationcoverage tại R2network192.168.2.0/24, cùng hai
bấtđồngR2H2/traffic0reachability. OriginalverdictE và rawobservations giữ nguyên;
không chọn labđểđánhfullpass hoặc sửaengine/snapshot/disableimportcheck.
Điểm cải thiện được xácnhận: nativeH3fail→pass và laboverallfail→pass.
Fullverifiedpass vẫnfalse theo bộtool bắtbuộc.

### Một thử nghiệm coverage-only riêng

Chỉ mở sau khi cả4gatefunctionalpass và BF chỉcóknowncoverageexception,
gap khớp source/publictopology. `bgp-origin-only-adaptation-v1` dùng nguyên
schema rule-v3, nhưng semanticgate chỉchấpnhậnset_originate; signature bảo vệ
mọi ASN/peer/address/activation/policy. Không chọn prefix thaymodel. Đây là
coverage-adaptation diagnostic khác với sửa một cấu hình FRR bị sai; không
coi nonconnectednetwork statement là invalidFRR. B1/A1/A2benchmark cũ khôngđổi.
3tests mới giữwrongprefix literal, bácnonorigin/noopoperationngoàiscope, và
emptyactions không tựxóa unsupportedprefix. **158BGPtestsPASS**.

Đúng1call7B,3844input/356outputtoken,API59.934s. Model trả6originatearrays
**bằng chính xác parent**, gồm statementR2 cũ; scopePASS nhưng không cónetwork
change. BF vẫnE, dođó khôngprepare hoặc chạylab mới. Giữ6actions/no-op và
negative outcome tại `runs/bgp-origin-adaptation-20261124-01`.

Rootlauncher adaptation đã viết và shellcheck, nhưng chỉ được prepare khi
scope và BF thậtPASS; hiện **chưa đủ điều kiện**, không giao user chạy nó.
Không chạy lại oldlab/campaign. [Review nativepass/no-op/hashes](../../results/bgp-rule-native-pass-20261124/summary.json).
5sourcegrader chính khớp hash cũ, staging7paths của user giữ nguyên. Không cộng
nativepass thành fullverifiedpass hoặc cậpnhật scoreprimary.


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

## Controller public-input thống nhất — 2026-11-25

Phiên bản `unified-public-bgp-v1` đã triển khai và khóa phương pháp cho pilot
2 ca BGP dev × B1/A1/A2 × 1 repeat: **6 quỹ đạo, tối đa26 call**, chưa gọi
model mới. Dùng Qwen3 4B pin digest; initial input/model/options/schema giống
nhau giữa ba phương pháp. Initial chọn đầy đủ ASN/peer/originate/policy từ
public topology/base, không lấy cấu hình parent của thí nghiệm lịch sử.
Renderer giữ interface/address public; không tự cứu quyết định mạng sai.

Hai agent có cùng repair union cố định (full plan, bảng policy/origin, hoặc
một policy có ID), tối đa5repair. A1 chỉ nhận literal `FAIL`; A2 nhận lỗi gốc
định vị trên object hiện tại. Kiểm context trước mỗi call; giữ raw/payload,
IR/config, token/time và verdict. Candidate lặp dừng stagnated; không chấm
lại candidate giống nhau để chọn verdict tốt. E/bất đồng chưa biết dừng phiên;
coverage đã có witness chỉ cho phép thử sửa, không chuyển E thành pass.

**Đã kiểm chứng offline:** 8 unit/contract tests đạt; 10 public necessary-guard
controls đạt;4 reference/fault controls được tái sử dụng sau đối chiếu nguồn,
cấu hình và evidence hash với calibration cũ. Guard pass không thay full
syntax/scope/lab/Batfish/export. Chưa xác nhận sức khỏe lab hiện tại; launcher
sẽ kiểm tra trước khi sinh. Chưa có kết quả hiệu quả model cho phiên bản này.

Receipt: `results/unified-controller-readiness-20261125/summary.json`.
Run: `runs/unified-dev-20261125-01`; giữ riêng primary/B0 và các diagnostic cũ.
Chưa mở rộng72dev hoặc eval. Sau pilot, xem terminal/error/repair cùng toàn bộ
chi phí trước khi quyết định đối chứng8dev.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev.sh run
```

Lệnh chạy trọn pilot đến điểm dừng đã chốt; cần mật khẩu sudo tại Terminal.
Không cần chạy lại calibration/campaign đã hoàn tất. Để dừng ở biên candidate
và restore, dùng Terminal khác:

```bash
bash ops/run_unified_dev.sh stop
bash ops/run_unified_dev.sh status
```

Chờ `safe_to_power_off: true` trước khi tắt máy. Tiếp tục bằng
`bash ops/run_unified_dev.sh resume`. Nếu mất điện giữa thao tác, inflight được
giữ để audit; không xóa marker, không tự sinh lại call chưa rõ kết quả.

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

## Inline v4 hoàn tất sau resume — 2026-12-05

6/6quỹđạo,0pass/6fail/0E,13call. Đã giải quyết outputcutoff trong pilot:
13/13done_reason=stop,0length;v3 có7length.12/13materialize được và có
renderedsyntaxpass(count gồm reuse,không là12toolrun độc lập). Một output
BGP01A2round1 bị outputvalidator chặn. BGP01 thiếu originate H2/H3 vàchặn
export/import;BGP02 vẫn chặnimportLAN cần nhận. Không tới mandatoryfull
lab/Batfish/export;không quy lỗi cho các toolchưa chạy.4agentstagnated.
Restorepass,khônginflight,freeze hợp lệ. Không chạy lại runv4.

Evidence:`results/unified-inline-v4-completed-20261205/summary.json`.
Tăngoutputbudget xử lý được completeness quan sát;feedback định vị chưa
cải thiện fullpass. Chưa chứng minh tốt hơn tổng quát,không đổi primary.
Đóng pilot4B này với kết quả âm. Bước nghiên cứu tiếp nên đối chứng7B nhỏ
cùng contract/settings phù hợp/tokenizer7B,hoặc cô lập sửa một object do
model chọn từcandidate hiện tại;không mở thêm campaign6trajectory dài
hoặc tăngprompt liên tiếp trước tín hiệu từ diagnostic có giới hạn.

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

## BGP patch admission theo điều kiện trước/sau — 2026-12-06

Nguồn:đã đọc toàn bộ3trangPDF đãnộp `../docs/Group12_Proposal.pdf`,SHA256
28cb9b5b018abad999c8775e1b3a1a357fea70cad08e9b3658bd46dcd5cf73a4.
§4/5/6 yêu cầu đo tựsửa,bảo toàn hồiquy,cùngđiềukiện so sánh và giữE;không
yêu cầu mọiBGP/model phải pass. Lượt này là diagnostic từparent đãcó,không
thay protocol/scoreB0/B1/A1/A2 hoặc216VN/288structured.

### Đã thực hiện offline

- Nối lại11attemptv6 và2objectedit4B/7B bằng raw→IR→FRRbytecheck/hash.
  FullIR cắt output không được giả cócandidate;7Bafterthiếu lab/coverageE
  không được gọi là regression đã chứngminh. V6round0 chưa có nativeexport
  nên leak ởround1 là mớiđượcquan sát,không đủbeforeproof để gọi regression.
- Replay260evidencepaths của fullpass181checks:rawsingle-policy patch tái
  tạo đúngIR đích,và bộnhận mới chấpnhận theo reportbefore/after tươngthích.
  Oracle/public/base/image/graders giữđúngpin. Manifestcũ thiếu filetopology:
  đã đối chiếu embeddedtopology/base trong payloadraw đãhash vớiviewhiện tại,
  khớpchínhxác;không bỏ qua pin hoặc tựsuy tươngthích.
- Inversecheckingfixture của patch thànhcông tái tạoIR cũ và mấtflow đãpass:
  guard từchối. Đây không phải một đềxuấtmodel mới để tuyênbốsửađượcleak.
- Patch4B ghiđèoriginate bị atomic-v2 chặn trước render;parenthash khôngđổi.
- Replaynegativecontrol thật senderallows/receiverdenies:receiverRIBabsence
  vẫnpass trong khi2senderadvertisements cóH2. Không dùng RIBnhận suyexport.
-77unit/contract/regressiontests đạt:scope/device/peer/flow,hash/evidenceseal,
  staleparent,no-op/cycle,đếmcallkểcảcodecblocked,retrygiữparent,regression,
  missing/coverage vàsenderdown/JSONrỗng. Đây không phải77labtests.

Evidencegọn:`results/patch-contract-study-20261206/readiness.json`,
`lineage-summary.json`,`sender-vs-receiver-replay.json` trong cùngthưmục.
Các folder chuẩn bị-01…-07 giữ tại chỗ với note,0model/0labcalls;chỉ-08 active.

### Quy tắc nhận patch đã triển khai

`bgp_patch_acceptance.py` tách khỏi grader. Runner neo parentID/hash vàhash
snapshot,tránh đổiIR/evidence giữa2proposal. HashIR sortkeysJSON,giữ thứtự
list/rule. Atomic-v2 kiểmtoàntransaction,tránhghi cùngfield hoặccha/con;
set_originate vẫn thaycảlist,khôngunion/dedup giúpmodel.

Mỗi propertykey gồm case/scope(tool+oraclefloworder+topology+image+grader),
device,propertyID vàexpectation. Chỉ giữpass cóevidenceđãhash vàđủchấtlượng.
Tách H2tạinguồnR4 trongFRRmainconnectedRIB/BGPRIB,routeRIBnhận vàsender
advertisements. Emptyad chỉ làbằngchứngnegative khiJSONđúngschema,phiên
Established,vàsourceroute/BGPRIB cần giữ vẫnđạt. Policyprobe diagnostic không
biến thànhassertionbắtbuộc. BF E/disagreement giữnguyên;nativeleak giữ riêng.

Candidate chỉ thànhparent khiít nhấtmột targetF→P được xácminh,tấtcả
preconditionparentP cònP cùngscope,không thiếuquality/coverage/disagreement.
Tiếntriển từngphần đượcghi riêng,không gọi fullpass. Fullpass vẫndo đủ5tool
vàchecks hiệnhành. No-op/cycle/codecerror/regression/insufficient giữparent,
lưu rawpatch/candidate/decision;mọicall tínhbudget. Retry cósummaryngắn patch
vừa bịtừchối vàeffects;khôngđưa patch181check hoặc cấu hìnhđích vào payload.

### Pilot chốt trước khi gọi model — chưa chạy do sudo

Chọn1parentBGP02calibrationleak ngày01/12:14senderleak quan sát,2chiều
H1↔H3pass,sourceR4main/BGPRIBpass,khôngcoverageE. Parent này là control
đãcó từpublicdata,không phải freshmodelsynthesis. ModelQwen2.5 7B pin
digest845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e;
context12288/output1536/temp0/seed539 cho cả2nhánh. Control dùngfeedback
hiệncó;treatment dùngmột sendercounterexample vàmột positiveflowđãđạt.
Cùnginitialparent,publicinput,schema,renderer,admission,grader;chỉfeedbackkhác.
Tốiđa2proposal/nhánh=4call(chặntrần8),dừngfullpass hoặcmandatoryblocked.
Chưa cócallmodel mới trongstudy;chưa có số liệu hiệuquảcontrol/treatment.

Hai controlnative hẹp còn thiếu,launcherchạy trướcmodel:
1.Atomicconversion của patch181check(tênsymbol khác) phảiđạt fullgrader
   và đượcadmissionnhận;không tự lấyreport181 cũ điền vào configmới.
2.Parentleak→denyallfixture phảihếtleak nhưngmấtflow vàbịguardtừchối.
Controlsaithìdừng;resume khôngđượcskipcontrolđãfail;luônrestore.

**Chỉ một lệnh Terminal cho toànphầncònthiếu:**

```bash
bash /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent/ops/run_patch_contract_study.sh
```

Launcher tựcdrepo,kiểmhash,dịchvụ,sudohealth rồi2controlhẹp+pilot;không
chạylạicampaigncũ. Summary:`runs/patch-contract-study-20261206-08/summary.json`.
Restore:`state.json` cạnhsummary và`session-*/restore.log`. Cóinflight sau
mấtđiện thìaudit,khôngxóamarker.Nếu pilotkhôngfullpass,runner tạo
`claude-handoff.json` từmộtproposal thật:gồmpayload,IRbefore/after,patch,
leak/positiveevidence,versions vàlệnhreplayadmissionofflinekhônggeneration.

**Trạng thái bàn giao:**chức năng vàreplayoffline đạt;2controlnative,pilot
model vàkếtluận hiệuquả cònchờTerminal sudo. Khôngtuyênbố đãsửa đượcBGP.

## Pre/post pilot hoàn tất — 2026-12-06

Đã kiểm lại rawpatch→atomicIR→FRR bytebinding,hashsnapshots,parentcheckpoint
vàreplaydecisioncả3proposal. ModelQwen2.5 7B,digest/settings/schema/renderer/
admission/grader giữđúngmanifest của study-08.1parent calibration đãcó,
2nhánh,1repeat;không phải freshsynthesis haybenchmarkB0/B1/A1/A2 mới.

| Nhánh | Proposal/modelcall | Đượcnhận | Fullpass | Kếtquảâm |
|---|---:|---:|---:|---|
| Control,feedbackhiệncó |1|1|1|Không|
| Treatment,counterexample+positive |2|0|0|1no_verified_progress,1cycle|

Control tựsinh7actions:giữoriginateH2ởR4,denyH2/defaultpermit trên2export
R4 và4importbindings khác. Không sửa giátrị giúpmodel. Graderđủ181/181
checkpass,0disagreement;145checkparentđãpass đượcgiữ. SourceR4H2trong
FRRmainconnectedRIB vàBGPRIB cònpass;14/14senderdirections khôngadvertise
H2;H1→H3 vàH3→H1 pass. Modelrequest không đọcpatch181checkcũ/cấu hìnhđích.
Đây làfullpassthật của repairtừparentcalibration,không phải sinh mạngmới.

Treatment chọnpermitchoH2/defaultdeny trên2exportR4. LeakH2vẫnquan sát
ở14directions;không targetF→P nênreject,parenthashgiữnguyên. H1↔H3 vẫn
pass,không córegression mớiđượcquan sát. Proposal2 tạo lại cùngcandidate,
đượcnhận diệncycle trước render/tool,không regrade đểchọnverdict tốt.

Pilot:0writeconflictblocked,1proposal cóverifiedtargetprogress(fix14sender
checks),0regressionproposal,1fullpass,0proposal thiếuevidence. Không dùng
2proposal treatment như2mẫuđộclập,khôngCI/superiorityclaim từ1parent.
Feedbackmới không tốt hơncontrol ở ca này;không chọn treatment làm mặcđịnh.

Hai calibrationhẹp trướcmodelđềuđạt,ghi riêngkhônggộp modelscore:
- Atomicconversion của historicalsuccessfullpatch đạtfullpass vàđượcnhận.
- Deny-allfixture sửa14senderchecks nhưngphá27checkđãđạt;guardtừchối.

3modelcalls thực,13920input/711outputtokens,tổngHTTPmodel101.862giây.
Control61.706giâymodel+42.157giâytool;Treatment40.157giâymodel(2calls)
+42.178giâytool(1run;cyclekhôngruntool). Tổngwallbao gồmcontrols/restore
không đượcđo độc lập nênnull,khôngsuy từfilesystemtimestamp. Restorepass,
khônginflight. Không chạy lạistudy-08 hoặcphầncallbudgetcòndư.

[Completed proof](../../results/patch-contract-study-20261206/completed.json)
gồmsha256raw/payload/patch/IR/evaluation. Negativebranch có
[treatment handoff](../../results/patch-contract-study-20261206/treatment-handoff.json),
nguyêndữliệuthật vàlệnhreplayoffline;chưa gửi dịchvụngoài. Hypothesis về
expectedboolean/observedpolarity khóhiểu hơnDENY/PERMIT chỉlàgiảthuyết,
không đượcgán nguyênnhân từmộtmẫu.

**Bước tiếp đềxuất:**chốt dev-only freshsynthesis→tốiđa2atomicrepair trên
BGP02 với cùngmodel/configvàadmissionđãkiểm. Initialpass phảighiinitialpass,
khônggieolỗi đểtạothành tích. Nếu cótínhiệu,đốichứngđủ8dev trước chọn/freeze
phiênbảnthaythế. Không mở eval/đổi primary hoặc kếtluận7Btốt hơn4B từpilot
này. Chưa chạy thêm modelcall tronglượt review kếtquả này.


### Fresh synthesis → Control atomic repair — chuẩn bị 2026-12-06

Đã nối runner `ops/fresh_bgp_dev.py` vào luồng sinh mới từ intent/topology/base
công khai. Thứ tự BGP02 rồi BGP01, mỗi ca một lượt, initial + tối đa 5 repair,
trần 12 call. Giữ model 7B/digest/options của Control study-08, context 12288,
output budget 1536, temperature 0, seed 539; không tăng budget khi output lỗi.
Initial dùng global BGP IR ngắn, patch dùng atomic-v2 và Control feedback.
Schema/parse chưa đạt thì sửa toàn output; có IR hợp lệ thì chỉ sửa bằng patch.
Renderer không tự bổ sung quyết định mạng. Parent calibration và patch 181/181
chỉ được đọc phía kiểm chứng, không làm parent hoặc đáp án gửi model.

Admission lấy target và precondition có bằng chứng từ report của chính parent
mới sinh. Patch xung đột/no-op/cycle/hồi quy/thiếu bằng chứng bị lưu và từ chối,
giữ parent. Grader và coverage guard giữ nguyên. BGP02 giữ kiểm tra H1↔H3,
H2 tại nguồn và sender export trên 14 chiều; full pass vẫn cần toàn bộ grader.
Lỗi render/FRR ghi rõ network chưa chạy; bằng chứng từng tool không bị thay thế.

Đã đạt 91 unit/contract test liên quan, gồm 14 test mới (mock/fixture, không phải
lab thật). Manifest/input/source hashes đã kiểm. Chưa gọi model trong pilot này.
[Readiness](../../results/fresh-bgp-prepost-dev-20261206/readiness.json).

Chạy đúng một launcher: `bash ops/run_fresh_bgp_dev.sh` (cần mật khẩu sudo).
Output riêng `runs/fresh-bgp-prepost-dev-20261206-01/summary.json`; restore trong
`state.json` và `session-*/restore.log`. Runner lưu payload/raw IR/feedback/patch,
parent/candidate hashes, từng gate, token/time và proof nếu thành công. Nếu chưa
đạt, `failure-analysis.json` chọn đúng một trajectory để phân tích. Chưa có số
đo initial/final thật nên chưa kết luận hiệu quả; primary và lịch sử giữ nguyên.


### Fresh pilot đã kết thúc — review 2026-12-06

| Ca | Initial | Repair đã gọi | Cuối | Patch bị từ chối |
|---|---|---:|---|---:|
| dev_ebgp_prefix_02 | fail: output incomplete | 5 | fail: budget exhausted | 0 |
| dev_ebgp_prefix_01 | fail: output incomplete | 5 | fail: budget exhausted | 0 |

Đủ 12/12 call dù Terminal trích dẫn thiếu dòng BGP01 round 5. Cả 12 raw response
có `done_reason=length`, output_tokens=1536; JSON bị cắt giữa object. Chưa có IR
hợp lệ, chưa có parent, chưa render/FRR/Batfish/lab/export evaluation; admission
chưa được thử bằng fresh candidate. Không được diễn giải thành 12 lỗi định tuyến.
BGP02 repair 1–5 cùng content hash; BGP01 repair 1–5 cũng cùng content hash.
Output sửa lặp lại và không vượt được trần sinh. Raw BGP02 còn có prefix `none`
và ID rule trùng trong phần đã thấy; đây là dấu hiệu lỗi bổ sung, chưa phải kết
quả validate toàn IR vì output chưa hoàn tất. Không tự đóng JSON hoặc cứu đáp án.

Tổng 51.382 input token, 18.432 output token, 2.369,840 giây HTTP model (~39,50
phút); không phải tổng wall time cả campaign. Restore pass, inflight null.
Giữ nguyên verdict, primary, grader và proof Control từ calibration trước đó.
[Review có hash raw từng vòng](../../results/fresh-bgp-prepost-dev-20261206/completed-review.json).

Trách nhiệm thiết kế: budget của patch ngắn được tái dùng cho full initial IR;
kiểm thử offline không chứng minh model có thể hoàn tất output trong budget đó.
Không chạy lại campaign đã hết ngân sách. Bước sau phải version riêng contract
initial gọn hơn hoặc budget initial phù hợp, kiểm chứng completion bằng diagnostic
ít call trước khi mở lab pilot mới; không âm thầm tăng settings của run cũ hoặc
suy rằng tăng budget sẽ tự sửa quyết định mạng. Chưa có fresh fail→patch→full pass.


### Fresh v2 — đã sửa và kiểm chứng bước output, 2026-12-06

Không ghi đè run v1. Diagnostic thực hiện tuần tự 5 model call, mỗi diagnostic
một call, không retry ngầm; mọi kết quả âm được giữ:

| Diagnostic | Kết quả thực |
|---|---|
| Budget initial 4096, schema cũ | JSON hoàn tất 1725 token; ID rule trùng |
| Feedback lỗi ID thật | Model sửa ID; còn prefix `none` |
| Gom lỗi contract thật | Model vẫn giữ prefix sai; fail |
| Schema prefix IPv4, initial mới | JSON hoàn tất 1793 token; không còn `none`, còn ID trùng |
| Feedback gom lỗi trên output schema mới | Model tự sửa ID; IR validate và render pass, 1796 token |

Không sửa IR phía client, không dùng parent calibration hay đáp án tham chiếu.
Prefix schema chỉ kiểm kiểu IPv4/prefix-length, không xác định prefix phải đặt ở
router nào hoặc permit/deny gì. Canonical network, ID uniqueness, refs vẫn kiểm
client như trước. Diagnostic cuối kiểm FRR 10.7.1 thật: 18/18 parser/daemon checks
pass trong container network-none; không phải lab peering/export/reachability.
Kiểm thử hồi quy liên quan: 98 pass. Raw/payload/config/report hashes, token/time
và toàn bộ 5 kết quả được lưu ở
[readiness v2](../../results/fresh-bgp-prepost-dev-v2-20261206/readiness.json).

Phương pháp opt-in `ops/fresh_bgp_dev_v2.py` tái sử dụng controller v1, atomic-v2,
pre/post và grader hiện hành. Initial và output repair 4096 token; atomic Control
patch vẫn 1536 token, cùng model digest 7B/options còn lại. Manifest tách
`initial_options` và `patch_options`, freeze code/schema/public input/proof. Không
so kết quả v2 như một thử nghiệm cùng output budget với v1. Gom lỗi chỉ áp cho
output contract; feedback mạng/atomic Control không đổi.

Pilot v2 đã prepare/check, chưa có model/lab call trong pilot: BGP02 rồi BGP01,
initial + tối đa 5 repair mỗi ca, trần 12 call. Không nhập diagnostic IR làm parent
sinh mới. Chạy `bash ops/run_fresh_bgp_dev_v2.sh` bằng Terminal có sudo.
Summary: `runs/fresh-bgp-prepost-dev-v2-20261206-01/summary.json`; restore trong
`state.json` và `session-*/restore.log`. Không chạy lại launcher v1 đã hết budget.
Còn thiếu bằng chứng fresh IR→network fail→atomic feedback→patch→full pass;
chưa đổi mặc định hoặc score primary vì output/FRR pass không chứng minh intent.


### Fresh v2 pilot review — 2026-12-07

3 model call thực; không sử dụng hết trần 12 vì điều kiện dừng. BGP02 initial
fail ID trùng, output-repair tạo IR hợp lệ và parser/daemon pass 18/18, scope
20/20. Lab 55 pass/13 fail, sender-export 13 pass/16 fail; Batfish E coverage
(31 pass/14 fail/1 E). 0 disagreement không chứng minh candidate đúng: native
có lỗi thực. Chưa có atomic patch: request builder gọi inline policy view và
ném `Cannot invent an unattached policy` khi gặp sentinel `none`. Runner bắt
PlanError qua ValueError rồi đặt terminal `context_blocked_before_call`; tên
này gây hiểu nhầm, chưa có đo đạc chứng minh overflow. Cần sửa adapter cho đúng
sentinel của global IR và phân loại lỗi trước call; không tự gắn permit/deny.

BGP01 initial IR/syntax/scope pass; native lab 68/68 pass, export tool pass
1 check (phạm vi export BGP02 không áp dụng). Batfish 26 pass/19 fail/1 E
origination coverage; 17 disagreement được giữ. Không có verified fail target
nên dừng đúng điều kiện hiện tại; không đổi E sang pass theo kết quả lab.

Restore pass, inflight null. Hai ca cuối đều E; full pass 0, atomic patch call 0.
Giữ run, primary và grader. Không resume run cũ để bỏ qua terminal hoặc sửa
manifest cũ. [Review](../../results/fresh-bgp-prepost-dev-v2-20261206/completed-review.json).
Ưu tiên kế tiếp: replay offline lỗi adapter từ đúng parent BGP02, sửa sentinel
và phân loại lỗi trong phiên bản riêng; đo request/context trước call. Sau đó
mới thiết kế continuation diagnostic có provenance parent/budget rõ ràng.


### Global-parent adapter đã xử lý — 2026-12-07

Lỗi được tái hiện từ đúng parent BGP02 v2. Request cũ gọi inline view vốn không
biểu diễn policy sentinel `none`; không phải tràn context. Module opt-in
`fresh_bgp_global_parent.py` gửi nguyên global IR/policy IDs/sentinel, cùng
parent hash và Control findings. Không quy đổi `none` thành deny/permit hoặc
gắn policy tự động. Atomic-v2 apply đã hỗ trợ global IR sẵn, không sửa codec.
Test xác nhận set_peer_policy trên chiều export `none` không sửa chiều import,
không mutate parent; context overflow và request-build error được phân biệt ở
summary continuation. Grader/render/feedback Control hiện hành giữ nguyên.

Replay request thật offline đạt: prompt 4880 + output1536 + margin64 <=12288.
102 regression tests pass, gồm4test mới. Chưa gọi model mới trong lượt này.
Bản prepare-01 (0call) được giữ; fixture test thiếu grader_status đã sửa trước
freeze bản chọn-02, không sửa manifest cũ. Run v2 vẫn check hash đạt.

Continuation chỉ BGP02, nhập parent/2 record từ fresh v2 với hash/evidence được
kiểm. Không sinh initial lại, không dùng calibration parent. Tổng trajectory
vẫn tối đa6call, nên tối đa4call mới. BGP01 không rerun; E/17disagreement giữ.
Nếu candidate mới E/thiếu evidence/hồi quy, guard giữ parent và ghi đầy đủ.

Launcher: `bash ops/run_fresh_bgp_global_continuation.sh` (Terminal cần sudo).
Output `runs/fresh-bgp-global-continuation-20261207-02/summary.json`, phân biệt
inherited/new call; restore trong `state.json`, `session-*/restore.log`.
[Readiness](../../results/fresh-bgp-global-continuation-20261207/readiness.json).
Đây là continuation diagnostic có đổi parent transport, không thay số primary
hoặc tuyên bố fresh→atomic fullpass khi chưa có lab/model evidence.


### Continuation thực đã chạy — 2026-12-07

Một call atomic, 14 actions, schema/render/FRR18 vàscope20 đều pass. Adapter
sentinel đã hết chặn; payload4880input,1344outputtoken,183.885giây API.
Model đạt15 check target F→P. Export từ13P/16F thành28P/1F; advertised H2
14/14chiều pass và H2 origination_available pass. Còn export policy cho peer
10.6.7.1 báo PERMIT; không dùng sự vắng mặt advertised để thay policy assertion.

Lab vẫn55P/13F, bao gồmconvergence/routes/H1→H3/H3→H1. Batfish31P/14F/1E
origination coverage,0disagreement. Không có verified regression mới (0), nhưng
47 insufficient entries gồm report/observations chưa đủ bảo đảm preconditions;
không diễn giải thành mọi điều kiện đã được bảo toàn. Admission reject,
parent hash35b5e54c… giữ nguyên. Candidate E được giữ, terminal
mandatory_evidence_blocked; không tự chạy3call còn dư hoặc chọn candidate làm
parent. Restorepass,inflightnull. Chưa đạt fresh fail→atomic→fullpass.

[Review và hash](../../results/fresh-bgp-global-continuation-20261207/completed-review.json),
[handoff một trajectory thật](../../results/fresh-bgp-global-continuation-20261207/handoff.json).
Không gửi dịch vụ ngoài. Tiến bộ nằm ở adapter và sửa một phần export; routing
chưa đúng, coverage còn mở. Không rerun campaign hay bỏ assertion để ép pass.
Bước tiếp cần phân tích scope patch và policy/import đang chặn kết nối, tách
khỏi nonconnected origination coverage; giữ negative result và grader hiện hành.


### Root-family / global-policy diagnostic — 2026-12-07

Phân tích payload continuation thật: Control lấy8findings đầu, tất cả đều
export policy; lỗi kết nối, peerStatePolicy và coverage không xuất hiện trong
8findings đó. Candidate trước còn14import `none`,13/14export bindings thành
policy denyH1+denyH2+permitH3, thiếubindingR5→R2. H2 advertised pass không tự
chứng minh policy đúng hoặc H1↔H3 được giữ. Việc model chỉ chú ý export do
payload thiên lệch là giả thuyết, không kết luận nhân quả từ một trajectory.

Diagnostic root-family giữ đủ export/traffic/peerStatePolicy/coverage quan sát
thực, cùng parent, model7B/digest, patchbudget4096 (khácControl1536). 1call
7560input/1312output,209.033sHTTP tạo đúng candidatehash4f9ff7… cũ. Atomic
reject cycle trướclab; giữnegative và không chạy labtrùng. Parent không đổi.

Thử tiếp1call với codec opt-in `bgp-global-actions-atomic-v1`: literal global
put_policy/set_binding tái dùng bgp_actions, kiểm xung đột trướcapply, renderer
không suy ý định. Không thay atomic-v2 hoặcgrader của run gốc. Generic system
contract nói rõ tác động mọi binding của shared policy. Feedback root-family
và summary candidate bị từ chối thay cho chép rawpatchdài. Đây là thay nhiều
thành phần diagnostic, không phải đối chứng cùng settings hoặc superiority.

Model sinh8actions/644outputtoken,6325input,97.391sHTTP; candidatehashba614b…
kháccandidatecũ, codec/renderpass, FRR parser/daemon thật18/18pass. Model tự sửa
allow-lan thànhpermitH1/denyH2/permitH3 nhưng vẫngiữ noneimport vàoriginate mọi
LANtrênmọirouter; policy no-lan-export vẫndeny cảH1/H3. Cácset_originate lặp
nguyên giá trị không phải sửacoverage. Chưa có bằng chứng route/intent đạt.
108regressiontestspass, gồm2feedbacktests+4codec mới. Không tự nâng parent.
[Readiness và mọi raw/hash](../../results/bgp-root-feedback-20261207/readiness.json).

Đãfreeze replay đúng1candidate mới,0generation,grader/prepostgiữnguyên:
`bash ops/run_bgp_global_policy_lab.sh` (Terminal cần sudo).
Summary `runs/bgp-global-policy-lab-20261207-01/summary.json`; restore trong
`session-*/restore.log` vàsummary. Launcher không sinh model hoặc retry; không
chạy lại campaign cũ. Draft root-feedback lab chưaprepare vìcandidatecycle.
Sau replay phải báo negative nếu network còn fail,khôngnối thêm prompt vô hạn.


### Global-policy candidate lab hoàn tất — 2026-12-07

Replay0modelcall; global candidateba614b… đạt export29/29checks, gồm H2 tại
nguồn,14advertised-directions và14policy assertions. Đây là tiến bộ so với
inlinecandidate4f9ff7… còn1export-policyfail, và parent gốc16exportfail.
Không còn chọnlababsence thaypolicy: cảhai phép kiểm export đều đạt.

Syntax18/18,scope20/20pass;labvẫn55P/13F(convergence,route,H1→H3/H3→H1).
Batfish31P/14F/1Eoriginationcoverage,0disagreement. Candidate vẫn14/14import
binding `none`, không sửa nguyên nhân peerStatePolicy đã quan sát từ parent;
nonconnectedoriginate cònnguyên. Không được quy kếtmọi lỗi route chỉ do một
nguyênnhân khi chưa có đối chứng riêng. Export pass không chứng minh flowpass.
Admission16targetF→P,0verifiedregression,47insufficient;reject vàparentgiữ.
Restorepass. Không cófullpass hoặcparentpromotion, khôngđổi primary/grader.

[Review có hash report/IR/frame](../../results/bgp-root-feedback-20261207/completed-lab-review.json).
Hướng sửa còn thiếu: modelphải chọn import bindings/policies cho traodoiroute
và giải quyết biểu diễn origination trong coverage, giữ H2 export deny đã đo.
Candidateba614b chỉ là bị từchối, không tự dùng làmparent. Nếu thử proposaltiếp
phải xuất phátparentđượcgiữ với fullfeedback về exportđãthử và lỗi native,
kiểm một giao dịch đồng thời cácobjectphụthuộc; không rerun replayđãhoàn tất.


### Đối chứng missing-IN A/B đã chuẩn bị — 2026-12-07

Phạm vi mới theo người dùng: tối đa2deploy,0Qwen,không sửa primary/grader/
coverage/assertions. A là candidate bịreject ba614b…, không phải parent controller
35b5e54c…. Đã verify source manifest, review hashes, sealed frame vàbyte-exact
render/config. Hash6config A/B/parent được ghi riêng ở
[readiness](../../results/bgp-import-ab-20261207/readiness.json).

13 nativefailIDs được giữ ở
[baseline table](../../results/bgp-import-ab-20261207/baseline-assertions.md).
47 insufficient:45 `coverage_or_infrastructure` là cácquan sátBF bịhạquality
vì reportBF tổngE;1check originationcoverage `unavailable`;1cờincomplete_report.
Không cómissing-evidence hoặc unmatched-ID trong47entries. Chi tiết từng ID,
property vàevidence tại `runs/bgp-import-ab-20261207-01/insufficient-analysis.json`.
Không diễn giải45entry như45lỗi hạ tầng độc lập hoặc45filemất.

A lịch sử đủ config/assertionbaseline nhưng không cóquery routes nhận theopeer
(0/14),không đủchuỗineighbordetail→sent→accepted→BGP/main/next-hop để suy nguyên
nhân. Bởi vậy dùng2deploy A/B, cùngreset/syntaxgate/isolation vànativegrader
`lab_ping_tester` timeout60s. Nativefail không làm bỏthu thập trạngtháicuối.
B chỉ thêmroute-map `DIAG_AB_IMPORT_ONLY permit 10`,khôngmatch/set,IN14peer
IPv4eBGPđangnone. Xóađúng cácdòngchẩnđoán khỏiB trảlại từngbyteA; export,
network,ebgp-requires-policy vàprofile không đổi. B không phải modelrepair.

Collector lưu runningconfig,neighborsdetail,summary,advertised,acceptedroutes
đúngpeer,BGPprefixpaths/fullRIB,mainRIB/nexthop; JSONrỗng/unrecognized khônglà
pass. Bảng42hàngpeer×3prefix chỉ kếtluận thiếuIN khi cùngprefixsentcảA/B,
acceptedchỉB vàevidence/Established/INruntime đủ. Prefixchưađượcsent sẽghi
senderBGPabsence hoặcOUTbindingdenytrongphạmvi exact-prefix explanation,
không gánnguyênnhânIN. Pythonpolicyexplanation khôngthay Batfish.

H2sourceR4/main/BGP và14exportdirections được ghi riêng; bấtkỳH2advertiseởB
được lưu violation. Native13assertions cũ được so theoID. A/B mới không chạy
Batfish: A lịch sửE giữnguyên,Bnot_run; khôngcófullacceptanceclaim.
6unit/contract tests đạt, kiểm cả2deploy/nohiddenretry/cleanup, smoke partial
summary42unknownrows đạt; FRR thật choB18/18pass. ChưadeployA/B,chưamodelcall.

Launcher duy nhất: `bash ops/run_bgp_import_ab.sh` (Terminal sudo).
Summary `runs/bgp-import-ab-20261207-01/summary.json`; bảng
`peer-prefix-table.json`/`.md`,diff`config.diff`,state`run-state.json`,restore
`restore/*-command.json`. Cleanup dừng2lab dựán,khôngresettriangle3 đểkhông
códeploythứ3. Khôngretryngầmnếugiánđoạn. Kếtthúcđợt sau đối chứng;chưa có
lượtmodelmới. Sau evidence thực mới chọnobjects bindingIN/OUThaiphíapeer,
policyIDs,originate/sourceRIB,accepted/BGP/main/returnflow để đưa vàofeedback;
controller vẫnphảipatch parentthật bằngatomic-v2+pre/post,khôngnhậpB làmđápán.


### Missing-IN A/B hoàn tất — 2026-12-07

Đúng2deployA/B,0modelcall,restorepass(hai lab dừng). Byte/hash vàdiff của B
chỉthêmINpermit14peer, OUT/network/profile/ebgp-requires-policy giữnguyên.
A native55P/13F; B68P/0F. Đủ13assertion cũ khôi phục:convergence1,routeprefix10,
H1→H3/H3→H1 2. A timeout60s với peerStatePolicy; B hết timeout,peerStateOK.
Không còn nativefail trongB. Đây là canthiệpchẩnđoán,khôngphải modelrepair.

Bảngtựđộnggốc có42unknownrows vì lệnh
`show bgp ipv4 unicast neighbors <ip> json` trảUnknowncommand trênFRRpin.
Đây là lỗi collector,không phải lỗi model/lab. Giữ nguyênraw/summary/tablegốc;
không deploythứ3 đểbù. Phân tíchoffline riêng version
`bgp-import-ab-offline-route-audit-v1` kiểm argv/returncode/rawJSON đúngpeer,
Established summary,running IN/OUT,advertised,acceptedroutes,prefixpaths và
mainRIB. Không giảcóneighbordetail,khoảngtrốngCLI ghi rõ. Đây không thaygrader
haycoverageguard.3contracttests mớiđạt(rawscope/emptyJSON/local-vs-peer).

Có4đốichiếu trực tiếp chứng minh cùngprefixsentcảA/B nhưng receiver chỉ nhận
validpeerpath/càiBGPRIB/mainRIBởB:

| Sender → receiver | Prefix | Next hop installed ở B |
|---|---|---|
| R1 → R2 |192.168.1.0/24|10.6.1.1|
| R1 → R6 |192.168.1.0/24|10.6.6.2|
| R6 → R5 |192.168.3.0/24|10.6.5.2|
| R6 → R1 |192.168.3.0/24|10.6.6.1|

A cácreceiver này có networkstatement/localpath nhưngpathlocalinvalid,
next-hop0.0.0.0 inaccessible/importCheckEnabledtrue,không có route mainRIB.
B validroute có peerId thật vànexthopactive/fibinstalled; khôngnhầm routeđược
học với networkstatementtựkhai. Trêncácchiều khác,A chưaadvertise nên không
kếtluận IN riêng chiềuđó; nhiềuchuyểnbiến ởB làhệquả lantruyền route trongmạng.
Canthiệp mởcùnglúc14IN giải thích13nativefail ởcấucấu hìnhnày,khôngchứngminh
mỗiIN riêng lẻ cầnthiết/đủ hoặc mọiBGPcase đềuphải mởpermit-all.

H2R4 connectedmain/BGPRIB vẫnhiệndiệncảA/B; rawadvertised+Established được
kiểmriêng đủ14chiềuB,0H2advertisements. Khôngdùngneighbor-detail thiếu đểđếm
14chiềulàthấtbạihayđạtmặcđịnh; bảnrouteauditgắnscopeevidencecụthể.
BF khôngchạymới:A lịch sửEgiữnguyên,Bnot_run. Originationcoverage vẫn chưađóng;
khôngnângB thànhfullpass,chọnB làmparent hoặcghiđè primary.

[Summary](../../results/bgp-import-ab-20261207/summary.json),
[assertion delta13ID](../../results/bgp-import-ab-20261207/assertion-delta.md),
[bảngpeer/prefixđãaudit](../../results/bgp-import-ab-20261207/peer-prefix-audited.md),
[rawhashaudit](../../results/bgp-import-ab-20261207/completed.json).

Đãchuẩnbị [next-model evidence](../../results/bgp-import-ab-20261207/next-model-evidence.json)
nhưngchưagọimodel. Phảitrìnhbàycùngnhauhaiđầumỗi peer,import/exportbindings,
policy allow-lan mà14peer parentthậtđangthamchiếu,originate/sourceRIB,validpeer
paths/mainRIB/nexthop vàhaichiềureturnflow. Parentthật35b5e54c… vẫnnoneIN và
allow-lanOUTpermitH2; kếtquảexportđạt củaA/B khôngphảikếtquảcủaparentthật.
Modelphải tựchọn cảquyếtđịnhnhập route vàchặnH2export trongtransaction
atomic-v2; put_peer cùngchildedit phải bịchặn overlap, hoặc dùng direction
edit disjoint. Giátrịset_originate vẫn whole-list,khôngtựxóađểnéBFcoverage.
B/DIAGpermitmapkhôngđượclấy làm đápánmẫu. Kếtthúcđợtđốichứng tạiđây,0callmodel.


### Post-AB atomic-v2 model proposal — 2026-12-07

Đúng1call7B từparentthật35b5e54c…,khôngconfigB/DIAGmap trongpayload. Prompt/
feedbackversionriêng,patch4096;digest/otheroptions/gradergiữnguyên. Input6925,
output3275,API590.425s/HTTP590.434s. Responsehoàn tất,khôngphảilỗitruncation.

19actions gồm6set_originate+13put_peer,quaatomic-v2/render. Diff thực chỉthay
13INnone→allow-lan;R1peerR6(10.6.6.1)cònnone. Sáuoriginate lặpgiátrịcũ,
OUTbindings vàpolicydefinitions khôngđổi. Modelchưasửađồngthờicácnhóm lỗi.

FRRthật18/18pass,publicprecheckpass nhưngkhôngchứngminhexportintent. Chạy
Batfishoffline trêncandidate mới,0native deploy/0modelcallthêm: verifygiữ
Eoriginationcoverage;14testRoutePoliciesmappedOUTđềuPERMIT thayDENY. Không
đượcdiễngiảithành14nativeadvertisements(vìnativechưachạy). Parentgiữ,không
fullpass/promote,khôngchọncandidateđểdeploynative. Draftreplaychưaprepare
đượcgỡtránhchạy nhầm.119regressiontestsđạt,gồm2feedbacktests mới về không
leakB/khôngbịacausalrow. Primary vàgrader khôngđổi.

[Completed + raw/hash](../../results/bgp-ab-evidence-repair-20261207/completed.json),
[handoff mộtpayload/patch](../../results/bgp-ab-evidence-repair-20261207/handoff.json).
Tiếnbộ:modelchọnINbinding saufeedbacknhưngbỏsótpeer/OUT/origination. Chưacó
bằngchứngnguyênnhânmodelbỏquacácnhómkhác. Kếtthúcđợt1call,khôngsinhthêmđể
chọnbest-of vàkhôngyêucầuuserdeploycandidateđãthấypolicyfail. Hướngnghiêncứu
kếtiếp:decisioncontract/obligationledger ngắn cho mọiobjectphụthuộc,giữ
atomic-v2/prepost vàgiátrịdomodelchọn,khôngcopyB làmđápán.


### Bảng nghĩa vụ và gate trước deploy — 2026-12-07

Đã triển khai opt-in `bgp-offline-obligation-ledger-v1`, dùng renderer atomic-v2,
export_witnesses, policy_action/publicprecheck, protocolscope và origination_gaps
hiệncó. Không đổi grader,coverageguard,atomiccodec/prepost. INlabel đúng là
routerR1 áppolicyIN chopeerR6/10.6.6.1, route nhận R6→R1;nhãnR1→R6 trước
đó chỉ là routeráp/peer,không phải chiều routeincoming.

| Nhóm | Parent thật | Replay patch cũ | Đề xuất mới |
|---|---|---|---|
| Thiếu IN binding |14open|1open(R1nhậntừR6)|14open|
| OUT H2 policy |14PERMIT/open|14PERMIT/open|14PERMIT/open|
| Origination ngoài coverage |15blocked|15blocked|15blocked|
| Necessary transfer H1/H3 |10open|0open|10open|
| H2source theo IRpublic |giữ|giữ|giữ|

OUTtheodấupolicyallow-lan và14bindings,không chấmdefinitionkhônggắn.
RequiredDENY được tính theo declared-origin scope của grader hiệnhành;
nonoriginprobe phảiđủmapping/action nhưngkhôngtựthêmDENYassertion. Native
absence H2 trêncả14chiều vẫnphảikiểmlab. INattachment là nghĩa vụ hoàn tất
chẩnđoán,khôngtựbiếnmọiIN thànhassertionintent. Necessarypolicy-transfergraph
phát hiệncut chặnH1/H3 nhưngkhôngthayroute/FIB/trafficgrader. Nonconnected
origination làcoverageblocked,khôngphảisyntaxinvalid;checker khôngxóa/sửagiúp.

Replay exact patch trước trêncloneparent tạođúngcandidate5cf24b…,đối chiếu
14OUTwitness với14BFtestRoutePolicies cũ và15gap vớiguardcũ,khớp. Checker bắt
INbỏsót và6set_originate khôngđổigiátrịđểlạigap. Positive/negativecontrols kiểm
INdirection,broaddeny,missingH2source,originlocation,nonoriginpolicyscope,
no-op khôngcónghĩavụcònmở. Khôngđọcfixturecontrol/diagnosticBconfig vào payload.

Saucalibration đãgọi đúng1Qwen7B pinned;input5803/output2344,API347.719s,
HTTP347.721s,done_reasonstop. Giữmodel/optionsnhưlượttrước(patch4096),schema
atomic-v2,prompt/feedbackhashversionriêng. Payload gọn cácnghĩavụparent,policy
references vàsummaryreplay;khônglấycandidatecũlàmparent. Codec khôngcóput_policy,
model phải chọn explicitpeerpolicy/binding hoặcput_peer chopeersdùngchung.

Kếtquả:13set_peer_policy chỉghi lại exportpermit nhưparent. IRcandidatehash
35b5e54c… bằngparent: atomicreject no_op. Không đổiIN/OUT/origination. Original
outcome earlyreject giữnguyên;ledger supplemental đượcchạyoffline trênclone
hợplệ đểxuấtđủmọinghĩavụ. 13unchangedactions chỉđượcghichúvìđểlạiOUTnghĩavụ
cònmở;khôngphạtmọiactiongiữnguyêngiátrị.0native deploy,khôngsinhcallthứ2,
khônglệnhsudo vìofflinefail/coveragecòn. Parent,primaryvàartifacts gốcgiữnguyên.

131testsliênquanđạt,gồm12testmới. Phầnreporting bắt thêmimport/export↔in/out
mappingbằngunitcheck,đãsửavàchạylạitrướcchốtkếtquả. Không suyprogressmodel từ
sốaction: hiệuquảproposal nàylà0;tiếnbộnằm ởchecker/replay/gate ngăn deploysai.
[Bảngtừngnghĩavụ](../../results/bgp-obligation-study-20261207/obligations.md),
[completed/hash](../../results/bgp-obligation-study-20261207/completed.json).
Rawrun `runs/bgp-obligation-study-20261207-01`,parent/replay/candidate-ledger,
replay-calibration,patch,unchanged-open-actions vàobligation-report đềuđượcgiữ.
Kếtthúcđợt đúnggiớihạn mộtproposal,khôngchọnbest-of hoặcđổiassertion đểpass.


### Complete decision table diagnostic — 2026-12-07

Opt-in `bgp-decision-table-v1` đổi outputcontract, khôngnốihướngdẫnFRR. Model
phảitrả2policyslotneutral(p1/p2),fulloriginatelist6router,IN/OUTrefs cho14peer.
Khôngđượcthiếu key,khôngdefaultđápán. Repair scopegiữpeerID/address/ASN/IPv4
activation đãverifiedcủaparent;đây khôngphảifreshfullIRsynthesis/modeltựsinh
FRRraw. Lowerchỉcopychoicemodel thành6set_originate+14put_peer(20actions)
quaatomic-v2. Schema khônggán p1/p2 nghĩa permit/deny và khôngchọnprefix/router.
Controlsbắtmissingkey,badpolicyref,badIPv4,wrongnetwork khôngrescued,broaddeny
khôngvượtledger;controlđúngchỉởphíakiểmchứng.135regressiontestspass,gồm4mới.

Đúng1callcùngQwen7B/digest/options4096/12288,temp0seed539. Prompt5865/output907,
API138.203s,HTTP138.212s,done_reasonstop. Modeltrảđủ6router/14peer/2policies;
rawtableschema vàderivedatomic/renderđạt. Không còn bỏsótnhưcácproposal13peer
trước,nhưngđây là completeness do contract,bấtđồngvớitínhđúngmạng vẫnđượcgiữ.

Modelchọnp1permit3LAN/defaultpermit,p2deny3LAN/defaultpermit;gắn p2IN,p1OUT ở
mọipeer. Originatevẫncả3LANtrênmọirouter. Ledger14INattachmentđãpresent nhưng
H1/H3necessarytransferbịchặn10mục,OUT14open,origincoverage15blocked. Khôngdiễn
giải14bindingpresent thành14routingfix. Candidate16d6cd… bịdừngoffline:
0native deploy,khôngFRR/Batfishthêm,vìchưavượtgate. Parentvàprimarygiữ.

Sanityaudit: wiremessages/schema/options khớppayload,counter5865 khớpAPI;
28IN/OUTchoices hạđúngdecisionmodel,khôngcóđảochiềutrongcodec. Chỉchứngminh
transport/metadata/literalhạđúng,khôngsuyrằngmodelđãhiểu/attendfeedback.
Khônggiảđịnhbảnmodelkháchoặctăngbudgettựgiảiquyết;schemahoànchỉnhkhôngđủ.
Khôngcallthứ2,khôngchọnbest-of. Kếtquảâmchủyếuthuộcvềquyếtđịnhmạng,mặc
dùcompletecontract/compactoutputđãgiảiquyếtmissingchoicesvàbớtlặpCLI.

[Completed + hash](../../results/bgp-decision-table-study-20261207/completed.json),
[handoff mộtcase/payload/table](../../results/bgp-decision-table-study-20261207/handoff.json).
Rawrun `runs/bgp-decision-table-study-20261207-01`. Fullpass/modelrepairchưađạt;
khôngcólệnhsudo vìofflinefail. Khôngđổi grader/coverageguard/prepost/primary.


### Public-facts input ablation — 2026-12-07

Phản hồi người dùng yêu cầu xử lý tiếp. Khônglặplạicùngrequest:giữschema/table,
model7B/digest,options4096/12288,system/public/finalobligationfeedbackgiống
controltablevừaâm. Chỉassistantmessageindex2 thayfullparentIRbadchoices bằng
fixedpeerID/address/ASN/activation metadata; cácpolicy/originatevaluescũ
khônggửilại. Đây làregeneration scopedfrompublicfacts,khôngphải standardA2.
Runner vẫnáp lựa chọn lênparentthật35b5e54c… quaatomic-v2/prepost,khôngcopyB.

Runtimeassert xácnhận1messagechanged,format/options/messageskhácgiữnguyên;
wire/counterkhớp5210token. Contextcontrol5865 giảm5210 nênđâylàinputablation
kèmlengthdelta,khôngchứngminh nguyênnhânnội bộmodel/quy luậttổngquát.
Đúng1call5210input/1007output,API143.614s/HTTP143.624s,stophoàn tất.

Modeltrảđủ6router/14peer,2policycùngpermit3LAN/defaultdeny,gắnIN/OUTpermitLAN.
So controlINdenyH1H3,kiểmnecessaryH1/H3transfer chuyển10open→0open(KEEP3→13
resolved);khôngcònchặnallowedLANs trongpolicygraph. NhưngOUTvẫn14PERMITH2,
originationvẫn15coverageblocked. Ledgerdừngoffline,0native deploy/khôngFRR/BF
thêm. KhôngđượcnóiH1/H3đãpassnativehaymodelđãsửathànhcôngchỉtừgraph.
Khôngcallthứ2,khôngđổiassertions/parent/primary.

Đãràđườngpromptvàlượttabletrước:messages/schema/optionsnguyênvẹn,tokenAPIkhớp
counter,literal28bindingsđúng. ChưacóbằngchứngfeedbackbịrơihoặccodeđảoIN/OUT;
khôngquykếtbackendmodelhiểuđượcmọiýnghĩatừpayloadconsistency.
[Completed/hash](../../results/bgp-table-public-facts-20261207/completed.json).
Đãcópartialprogressởpolicyreceiving;OUT/sourceeligibilityvẫnchưađạt. Cần
phânbiệtsourceavailabilityvàremoteadvertisementtrongpublicspec:advertise_hosts
chứaH2nhưngdeny_export_hosts cũngchứaH2;graderhiểulàH2cótạinguồnnhưngkhông
export. Tínhmơhồ/groundingcủanhãnnàychỉlàđầumốicầngiảithích/kiểmriêng,
khôngchứngminhđólànguyênnhânmodelbỏquayêucầu. Khôngchỉnhpublicraw/benchmark.


### Staged source-selection model candidate vượt offline — 2026-12-07

Tiếp tục theo yêu cầu người dùng, không kết thúc ở modelfail. Đã tách public
predicate bằngcodeversion `public-bgp-prefix-predicates-v1`: host/prefix cótại
nguồn,remotelearningvàforbiddeneBGP làcácpredicate độc lập. Prefix/interface/
physicalattachment lấypublicspec/topology,khôngoracle/reference/configB.
Đây làstructured-public diagnostic,khôngtínhVietnameseend-to-end hayprimary.
TestscheckBGP01khônghardcodeH2ban,BGP02H2sourcecótạiR4nhưngkhôngexport.

Ba call staged được giữ đầyđủ:
1. Typedpredicate fulltable: model IN/OUTpermitH1H3,denyH2 đúng; orig14gap và
   H2sourcebịbỏ. Khôngpromote/chạy lab.
2. Origin-only relation follow-up cùnglatestownpolicy/bindingdraft: modelchọn
   nhiều routernguồn, sửaH2source nhưng14gapcòn. Khôngpromote/chạy lab.
3. Single-origin host-LAN contract: modeltựchọn H1→R1,H2→R4,H3→R6,55outputtoken.
   Lower dùngđúngchoice,khôngtựrelocatewrongsource;controlR2choH2bịgiữsai và
   phảiđểcheckerchặn. Đây làphạmvisingle-originrepairhẹp hơnrelationnhiềunguồn,
   khôngđượcdiễngiảithànhrawFRR/end-to-endVietnamese hoặctổngquátmọiBGPcase.

Policy/binding cuối làlựachọnmodel ởstage1 được giữ trongownrejected draft;
origin cuối làchoice stage3. Khôngchọnbest-of/patchghéptừreferencehoặcB;actual
parent35b5e54c… luônđượcgiữ,final20atomic-v2actions ápcloneparentthật. Lựa chọn
ASNs/peeridentity/address/activationhợp lệđãcó ởparent đượcgiữtheorepairscope.
Mọiintermediate/failure/rawpayload/hashđượclưu. Modelcontext/options/digest7B
khôngnâng giữađợt. Candidatecuối26e804f….

Offline thực: 14INbindingsđủ;0originationgap;H2sourcegiữ;necessaryH1H3graphđạt.
FRRsyntax/daemon18/18pass;Batfishverifierpass;14mappedOUTprobes đềuDENY H2
(2requiredoriginassertions và12diagnosticnonoriginprobes đúngscopegrader).
Chưanative,khôngfullpassclaim.146regressiontestspass(typedfacts/sourcechoices/
wrongchoice-not-rescued,atomicguard,vàtargetwitnessbridge).

Đã phát hiện mapping conditionalscope trongpre/post: parentfakeorig6router
có14export_policytargetfail; khifinalsourceđúngcòn1originR4,graderpháthành
12policy_probe thayvìexport_policy. Snapshotgốc bỏdiagnosticprobes nênidentity
cũthiếuevidence dùcùngmappedOUTcógiátrịthật. Adapterversion
`parent-out-target-witness-bridge-v1` giữrawgrade/frame,ghibổsunglineagewitness
vớicùngNode/peer/prefix/direction/policyresponse,expectedcũ,observedthậtDENY
hoặcPERMIT. Khôngđổi/currentgrader/full_passflag,khônglấylabđiềnBF,khôngxóa
coverage/disagreement. Unconditional applyadaptermớitheomanifest,khôngchọn
admissionnàocólợihơn. TestPERMIT khôngthànhpass,wrongdirectionmissing vàBF E
khôngđượcwaive. Calibration14OUTresponseBFthậtkhớp12aliased+2currenttargets;
missingnativevẫnbịguardreject,khôngfullpass từcalibration.

Chuẩn bị đúng1native deploy,0generation bằng `bash ops/run_bgp_model_full_lab.sh`.
Manifestfrozen: `runs/bgp-model-full-lab-20261207-01/manifest.json`. Saveoriginal
frame/admissionvàtarget-alignedframe/admissionriêng,gradedstatusgiữnguyên.
Chỉkhiđủfullgrader+guard mới tạoacceptedcheckpointriêng;historicalparentstate
khôngghiđè. Restoređưa2labdựánvềstopped,khôngresetthêmtriangle3.
[Readiness/hash/stagecosts](../../results/bgp-staged-model-20261207/readiness.json).
Summary/nativeproof chờsudo tại `runs/bgp-model-full-lab-20261207-01/summary.json`.


### BGP02 staged diagnostic FULL PASS đã xác minh — 2026-12-07

Native launcher đãhoàn tất1attempt,0generation,restorepass. Đọcrawfullgrader
vàverifysealedframes/checkpoint/configIRhash: candidate26e804f… đủ5toolpass:
syntax18,protocolscope20,nativelab68,Batfish46,export29;181recordedcheckspass.
Con số181 bao gồm12diagnosticnonoriginpolicyprobes,khônggọitấtcảlàmandatory;
currentmandatoryassertionsđềuđạt. H1→H3/H3→H1pass,H2sourceR4còn,14sender
advertisedchecks khôngH2,0Batfish/labdisagreement. Coverageorigination đãđóng.

Pre/postguard accept/promote/full_pass true:29targetF→P,0regression,
0insufficient. Originalgraderpass cótrước targetwitnessbridge; rawreportvà
frame/admissionoriginalgiữnguyên. Originalidentityadmission thiếu12targetdo
export_policy→policy_probe đổivai tròkhiorigđúng;adapter dùngactual14mapped
OUTactionDENY,khôngthaygrade/fullpassflaghoặctắtassertion. Acceptedcheckpoint
riêng `runs/bgp-model-full-lab-20261207-01/accepted-parent.json` cóseal/hashđã
verify. Historicalsourcecontroller/run khôngđổi,parent35b5e54c… đượcgiữlịch sử.

Đây làthànhcôngcủadiagnostictrênseen-devcase,policy/sourcevaluesdomodelchọn
saupublicpredicate/stagedsourcecontract. Có3callmodeltrướcnative,gồm1origin
relationfail;khônggiấuresultâmhoặctínhthànhtiếntrìnhA2freeze từđầu. Contract
đãđổitrongdev;thànhcôngnàychứngminhmodelchoices→atomictransaction→fullverified
config khảthi,khôngchứngminhfeedbackmethodtốt hơn,B1/A1/A2score hoặcVietnamese
end-to-end. Primary216/288 vàB0/officialverdicts giữ nguyên.

[Fullproof/rawhash](../../results/bgp-staged-model-20261207/completed.json)
·[Traceparent→feedback→model→patch→fullpass](../../results/bgp-staged-model-20261207/repair-chain.json).
Bước sau:khóa1methodđầyđủ,tránhchọnschema/prompttheo từngcase,ràđốichứng8dev
vớicùnginitial/model/options/repairbudget choB1/A1/A2,ghiinputmodevàdiagnostic
extension riêng. Chưacậpnhậtscorechínhthứchoặctuyênbốsẵnsàngnộptoànbộđồán.
Khôngrerunproofđãhoàn tấtđểchọnkếtquảđẹphơn.


## 2026-12-07 — Contract sinh mới trước đối chứng 8 dev

Đã triển khai `bgp-fresh-host-source-v1` trong
`src/a1_intent_routing/bgp_fresh_choice.py` và prompt version hóa tương ứng.
Model tự chọn ASN, peer/address/remote-AS/activation, policy và binding; chọn
một router nguồn cho mỗi LAN host. Renderer chỉ chuyển lựa chọn nguồn thành
originate và giữ interface/base công khai. Không lấy peer từ parent calibration.
Phạm vi biểu diễn này chỉ hỗ trợ một nguồn cho mỗi LAN host, không thay thế
BGP multi-origin hoặc raw FRR tổng quát.

Đây là **structured dev**; không dùng để thay số đo Vietnamese end-to-end.
Đã chuẩn bị 8 request dùng model/digest Qwen 7B đã pin, ctx12288/output4096,
temperature0/seed539. Mỗi ca có một payload ban đầu dùng chung B1/A1/A2.
A1 repair helper chỉ trả literal `FAIL`, cùng schema/options với A2; chưa nối
helper này thành campaign controller hoàn chỉnh. Prompt tokens 1188–2622,
cả 8 request đều đủ ngân sách đầu ra và margin64 theo tokenizer Qwen2.5.

9 unit/contract tests đạt: không đọc oracle/reference/run/fixture trong bộ tạo
request; không tự điền peer, sửa ASN, di chuyển nguồn; giữ thứ tự policy và base;
policy không gắn vẫn gây lỗi; positive control offline đạt. Đây không phải
kiểm chứng lab mới. Bộ kiểm roundtrip xác minh 141 evidence hashes của BGP02
đã đạt; IR khôi phục giống hệt và cấu hình R1–R6 giống từng byte. Tái sử dụng
bằng chứng này chỉ cho cấu hình đó, không suy ra model mới đã sinh đúng.

Bằng chứng: [preflight](../../results/fresh-choice-dev-20261207/preflight.json),
[roundtrip](../../results/fresh-choice-dev-20261207/equivalence.json).
Raw manifest/payload: `runs/fresh-choice-dev-preflight-20261207-01/`.
Lệnh kiểm tra lại không gọi model:
`runs/batfish-venv/bin/python ops/prepare_fresh_choice_dev.py check`.

Chưa freeze/chạy campaign, 0 model calls, 0 deploy mới. Việc còn lại là nối
contract vào controller atomic-v2/pre-post với parent được chấp nhận, kiểm
history sau patch bị từ chối, interruption/restore và calibration của luồng mới;
sau đó mới mở đối chứng 8 dev. Không tính diagnostic đã đạt thành điểm của
phương pháp mới; primary và verdict lịch sử giữ nguyên.


## 2026-12-07 — Controller fresh-choice đã nối và khóa trên dev

Đã nối `bgp-fresh-host-source-v1` vào controller mới
`src/a1_intent_routing/fresh_choice_controller.py` và
`ops/run_fresh_choice_dev.py`. Run riêng:
`runs/fresh-choice-dev-20261207-01/`. Đây là phương pháp hybrid structured dev;
B1 sinh IR một lần rồi render, không thay B1 raw-FRR lịch sử hay số đo tiếng Việt.
Model Qwen2.5 7B/digest/options giữ đúng preflight, không thay giữa các nhánh.
8 ca × B1/A1/A2 × 3 repeat = 72 trajectory, trần 312 call.

BGP bắt đầu bằng payload công khai và IR của chính model. Chưa có parent hợp
lệ thì sửa full output; khi có parent dùng atomic-v2, cùng schema và số vòng
cho A1/A2. A1 chỉ có literal `FAIL` ngoài dữ liệu công khai/output của chính nó
và binding parent do runner cấp; không nhận lỗi, expected, số lỗi hay lý do guard.
A2 nhận Control findings hiện có (tối đa8) và tóm tắt bản sửa bị từ chối.
Mọi đề xuất đều tính ngân sách; xung đột/no-op/cycle bị chặn trước deploy.
Guard chỉ promote khi có target tiến triển đã xác minh và giữ các điều kiện
parent đã đạt. Frame gốc, frame có ánh xạ witness và verdict grader được lưu
riêng; không đổi grader/coverage hoặc lấy bên tool thuận lợi hơn.

Đã kiểm tra 76 unit/contract/regression tests, trong đó16 test controller mới:
fresh fail→atomic feedback→guard pass bằng fixture, ghi đè originate, no-op,
regression, thiếu evidence, A1 không rò feedback, B1 một call, lỗi output tốn
ngân sách, parser non-BGP, checkpoint tamper, lock/restore, status read-only và
phục hồi lượt gián đoạn. Đây không phải76 kiểm chứng mạng thật.

Không chạy lại campaign/calibration đã hoàn tất: 233 file inventory cũ còn
khớp; kiểm lại5719 file source/evidence được niêm phong và dựng lại16 config
control đúng byte. Các assertion reference pass/fault fail được tính lại từ
report cũ. Freeze mới lưu cả receipt/hash evidence lịch sử; không suy health
hiện tại từ lần restore cũ. Launcher vẫn query health, kiểm model/digest/context
và clean lab trước khi gọi model. 0 model call, 0 deploy mới trong bước này.

Chạy cả campaign (có thể nhiều giờ;312 là trần, không phải call bắt buộc):

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_fresh_choice_dev.sh run
```

Launcher cần mật khẩu sudo, đã kiểm phần không cần root. Kết quả nằm tại
`runs/fresh-choice-dev-20261207-01/summary.json`; trạng thái restore tại
`state.json`, log tại `session-*/restore.log`. Có E/coverage/disagreement chưa
đủ bằng chứng sẽ dừng để xem xét, không tự retry.

```bash
bash ops/run_fresh_choice_dev.sh stop
bash ops/run_fresh_choice_dev.sh status
# Tiếp tục sau một lần dừng đã restore:
bash ops/run_fresh_choice_dev.sh resume
# Nếu mất điện/kill khi còn inflight: giữ lượt đó E, restore trước rồi resume:
bash ops/run_fresh_choice_dev.sh recover
bash ops/run_fresh_choice_dev.sh resume
```

`stop` có thể hủy stream đang sinh và tính call đó là E; không sinh lại ngầm.
Trong lúc tool đang chạy phải chờ tool kết thúc/timeout và restore; chỉ tắt máy
sau khi status báo `safe_to_power_off: true`. `recover` không tự chọn một raw
response còn dở làm kết quả tốt hơn và không hoàn lại ngân sách đã tiêu.

[Receipt controller](../../results/fresh-choice-dev-20261207/controller-readiness.json).
Chức năng controller đã triển khai; công cụ có control cũ tương thích; hiệu quả
model của campaign mới vẫn chưa đo. Full pass BGP02 staged trước đó giữ nguyên
phạm vi diagnostic. Không suy cải thiện tổng quát hoặc cập nhật score chính thức.
