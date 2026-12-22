# Audit environment_error pilot v2-03 — 2026-11-11

Hai pilot đã hoàn tất, không resume. Giữ nguyên kết quả lịch sử; không gọi Qwen,
không chạy tập evaluation, không đổi oracle, prompt thực nghiệm hay model.
Run replay riêng: `runs/dev-env-audit-v2-03-20261111/` (local, không đưa raw run vào Git).

## Inventory và mẫu số

Đọc `AGENTS.md`, `docs/progress.md`, hai `*-pilot/results.json`, controls report
`results/dev-acceptance-v2-controls.json`; đối chiếu từng summary/record và toàn bộ
record vòng: **6 trial environment_error, 6 vòng environment_error**, repeat 0.
Structured: 32 trial = 4 pass + 22 fail + 4 unsupported + 2 environment_error.
Vietnamese: 24 trial = 9 pass + 11 fail + 4 environment_error. Repeat cấu hình runner
là 1 lượt, không có repeat 1/2. Hai subprocess pilot exit 2 do có environment_error;
workflow completed không có nghĩa tất cả trial pass. Controls report vẫn ghi
“pilot results pending” là nội dung lịch sử, không sửa hồi tố.

Inventory máy đọc được: [audit.json](../../runs/dev-env-audit-v2-03-20261111/audit.json).
Mỗi entry có summary, record, candidate và hash, lỗi gốc, stdout/stderr đầu tiên,
exit code, lifecycle summary/load logs, chuỗi lifecycle commands và log replay.

| Trial (repeat 0) / round | Bước đầu lỗi, exit | Nguyên nhân có bằng chứng | Cũ | Replay sau sửa | Log mới |
|---|---|---|---|---|---|
| structured dev_ebgp_prefix_01 A1 / 0 | BGP summary parser; query 0, exception parser | Default-VRF BGP đã nạp; no default IPv4 activation, không neighbor activate; hai query trả `{}` | environment_error | Syntax pass; query/parser xác nhận candidate thiếu peer IPv4; chưa replay lab đầy đủ | [A1](../../runs/dev-env-audit-v2-03-20261111/after-addresses/structured-dev_ebgp_prefix_01-A1/report.json), [parser](../../runs/dev-env-audit-v2-03-20261111/parser-replay.json) |
| structured dev_ebgp_prefix_01 A2 / 0 | BGP summary parser; query 0, exception parser | Cùng kiểu cấu hình và cùng triệu chứng; đã replay riêng | environment_error | Như A1; không suy trajectory agent sau vòng bị dừng | [A2](../../runs/dev-env-audit-v2-03-20261111/after-addresses/structured-dev_ebgp_prefix_01-A2/report.json) |
| Vietnamese dev_ospf_01 A2 / 1 | syntax daemon_load, 2 | FRR từ chối `router ospf 1` vì ospfd chạy default instance; substring `is not running` phân loại nhầm | environment_error | Candidate fail tại daemon_load, exit 2 trên cả R1–R3 | [OSPF](../../runs/dev-env-audit-v2-03-20261111/after-addresses/vietnamese-dev_ospf_01-A2/report.json) |
| Vietnamese dev_ebgp_prefix_01 A2 / 1 | sixrouter load R1 `vtysh -b`, 13; wrapper 2 | Neighbor `10.6.6.2` là địa chỉ local R1; deploy đã thành công | environment_error | Candidate fail tại syntax/load cô lập, exit 13; chưa xác minh reset thật sau sửa | [BGP01](../../runs/dev-env-audit-v2-03-20261111/after-addresses/vietnamese-dev_ebgp_prefix_01-A2/report.json) |
| Vietnamese dev_ebgp_prefix_02 A1 / 2 | sixrouter load R1 `vtysh -b`, 13; wrapper 2 | Cùng self-neighbor; cleanup và deploy exit 0 | environment_error | Candidate fail tại syntax/load cô lập, exit 13; chưa xác minh reset thật sau sửa | [BGP02 A1](../../runs/dev-env-audit-v2-03-20261111/after-addresses/vietnamese-dev_ebgp_prefix_02-A1/report.json) |
| Vietnamese dev_ebgp_prefix_02 A2 / 1 | sixrouter load R1 `vtysh -b`, 13; wrapper 2 | Cùng self-neighbor; cleanup và deploy exit 0 | environment_error | Candidate fail tại syntax/load cô lập, exit 13; chưa xác minh reset thật sau sửa | [BGP02 A2](../../runs/dev-env-audit-v2-03-20261111/after-addresses/vietnamese-dev_ebgp_prefix_02-A2/report.json) |

## Chẩn đoán và thay đổi

BGP structured: lỗi gốc là `evaluation/lab/0019-command.json` trong từng trial,
stdout `{}`, exit 0. Lifecycle tương ứng đã pass tại
`runs/sixrouter/evidence/20261111T030051-233644+0700-six-reset/summary.json` (A1) và
`20261111T030300-222925+0700-six-reset/summary.json` (A2). Cấu hình trong candidate
có `router bgp` đúng ASN, không VRF riêng, có `no bgp default ipv4-unicast` nhưng
không activate neighbor. Replay kiểm tra `show daemons`, running-config,
IPv4 summary, all summary, VRF và địa chỉ kernel trên từng router: running-config
có default BGP instance và AF IPv4 chứa network nhưng không neighbor activate;
bgpd có mặt; cả hai summary rỗng. Reference cùng ca có summary peers/ASN được parser
cũ và mới chấp nhận, dù không có link giữa các container cô lập. Vì vậy ở trường
hợp này `{}` phản ánh không có peer IPv4 hoạt động trong cấu hình, không phải
lệnh không thực thi hay đơn thuần chưa hội tụ. Exit 0 chỉ xác nhận lệnh thực thi.

`resolve_empty_bgp_summary` chỉ xử lý khi có **đủ** daemon bgpd, all summary rỗng,
một default-VRF instance trong cấu hình đã nạp, tắt default IPv4 activation,
AF IPv4 và không activate. ASN quan sát lấy từ running-config, có ghi nguồn;
không bịa ASN từ `{}`. Lab ghi violation `bgp_ipv4_activation` và tiếp tục chấm
peer/RIB. Không đủ bằng chứng hoặc shape khác vẫn environment_error. Không xem
mọi `{}` là fail hay mọi `{}` là hạ tầng. Test phủ daemon thiếu, VRF, activate,
all-AF khác và cấu hình rỗng. OSPF không BGP vẫn unresolved trong diagnostic BGP,
không áp quy tắc này cho ca không yêu cầu BGP.

OSPF: parser `vtysh -C` exit 0, nhưng load thật exit 2 ngay tại `router ospf 1`,
kèm `% OSPF is not running in instance mode` và Unknown command cho router-id.
Lab và syntax container đều dùng ospfd mặc định, không `-n` instance. Public spec
cho sửa routing, không cho đổi chế độ khởi động daemon; schema/prompt chưa diễn đạt
riêng instance mode. Kết luận chính xác là candidate không load được trên hợp đồng
lab đang triển khai; không tuyên bố câu lệnh FRR này luôn sai. Gate phải bắt ở
**daemon_load**, trước lab. Sửa phân loại chẩn đoán cụ thể, không bật instance mode,
không thay candidate. Nếu muốn hỗ trợ instance cần thay thiết kế riêng, ngoài audit.

Sixrouter: ba lifecycle summary lỗi lần lượt là
`20261111T045031-044502+0700-six-reset`, `20261111T045741-169698+0700-six-reset`,
`20261111T050136-432047+0700-six-reset` dưới `runs/sixrouter/evidence/`.
Lệnh đầu thất bại lần lượt `109-command.json`, `119-command.json`, `119-command.json`:
FRR exit 13, `% Can not configure the local system as neighbor`, dòng neighbor
`10.6.6.2 remote-as 65006` trên R1. Lượt đầu inventory không có sixrouter cần xóa;
hai lượt sau destroy exit 0. Cả ba deploy exit 0. Do đó không có bằng chứng lỗi reset
độc lập hoặc lỗi sót lab từ candidate trước. Mỗi candidate tự chứa self-neighbor;
replay từng candidate nguyên bản trên namespace mới cũng bị FRR từ chối khi địa chỉ
nền hiện diện. Các router khác cũng có self-neighbor (chi tiết report), không chỉ R1.

Syntax gate cũ có daemon nhưng không interface/address kernel giống lab, nên bgpd
không thấy IP local lúc load. Sửa tạo dummy interfaces và địa chỉ cố định topology
trong container `--network none` trước load, tương ứng địa chỉ nền do Containerlab
cấp trước `vtysh -b`. Không nối mạng/đụng namespace host hay lab khác. Lỗi tạo interface
hoặc gọi Docker vẫn environment_error. Evaluator giờ lưu stdout/stderr/exit của
subprocess lifecycle bằng Evidence, và gắn command logs vào lỗi evaluator; không chỉ
lưu CalledProcessError mất ngữ cảnh như trước.

## Replay và kiểm tra

`before/`: snapshot verifier cũ và replay nguyên bản tái hiện OSPF environment_error,
BGP `{}`, self-neighbor bỏ lọt syntax. `after/`: thử có dummy interface nhưng chưa
địa chỉ nền, vẫn bỏ lọt self-neighbor, giữ nguyên để chỉ rõ điều kiện thiếu.
`after-addresses/`: địa chỉ nền + candidate gốc, bắt OSPF và cả ba candidate BGP lỗi
load; structured BGP syntax pass nhưng query/parser phân loại thiếu activation.
`parser-replay.json` lưu 48 probe theo từng router, gồm lỗi parser cũ và kết quả mới.

Đối chứng mới: ba reference dev_ospf_01/dev_ebgp_prefix_01/dev_ebgp_prefix_02 đều
syntax/load pass; hai reference BGP giữ shape summary được hỗ trợ. Ba fault candidate
lưu sẵn của cùng ca cũng syntax/load pass: các fault cost/announcement/filter là lỗi
semantic, không được biến thành syntax fail. Log ở `fault-controls-corrected/`.
`fault-controls/` dùng nhầm đường dẫn không tồn tại, chỉ là diagnostic complete-router-set
fail, **không tính làm đối chứng**; giữ nguyên lần thử, đã kiểm lại đúng candidate.

56 unit/contract tests đạt (`unit.json`). 6 audit tests trên artifact v2-03 đạt
(`historical-integration-audit.json`), gồm controls, restore, budget/context và
packet capture chiều đi. Đây là audit bằng chứng cũ, **không phải integration mới**.
`git diff --check` đạt. Không chạy model, evaluation, commit/push hoặc sửa Git index.

## Còn mở và điều kiện bàn giao

`state.json` ghi runner/process/container và quyền: Docker truy cập được nhưng
`sudo -n true` exit 1, yêu cầu mật khẩu. Không có runner pilot khác quan sát được.
Không thể chạy reset sixrouter/reference đối chứng và restore lab nền bằng runner
root trong phiên này. Chỉ tạo rồi dọn syntax containers; triangle3 nền được giữ nguyên.
Không suy trạng thái lab hiện tại từ log restore cũ.

Cần replay thật chuỗi reset → candidate → reset → reference đạt, cùng các fault
semantic OSPF/BGP trên grader mới, kiểm tra isolation, rồi restore nền. Hội tụ,
packet capture/đường đi, phát hiện đúng fault và cơ chế lưu log lifecycle mới chưa
được kiểm chứng trực tiếp sau sửa. Không cần sửa candidate để pass.
ECMP/all_paths không đủ chứng cứ vẫn chưa chấm được theo coverage/schema hiện tại;
không hạ thành fail cấu hình hoặc pass mặc định.

Kết luận trước integration (được thay thế bởi đối chiếu bên dưới): **chưa đủ căn cứ đóng audit.** Có thể dùng inventory cho mô tả lỗi cấu hình, nhưng sáu trajectory dừng sớm
không cung cấp kết quả agent với grader đã sửa. Không sửa lịch sử hoặc giả lập các
vòng repair chưa sinh; mọi replay tiếp theo dùng run ID mới và giữ v2-03 nguyên bản.

## Integration replay đã chuẩn bị — chờ Terminal sudo

Entry point `scripts/replay_dev_env_audit.py` dùng chung CLI
`benchmark_evaluator.py --split dev`; không import/gọi model và không resume.
Preflight mới ở `runs/dev-env-audit-v2-03-integration-preflight-20261111-01/`:
kiểm identity/path/hash của sáu candidate gốc theo audit, đối chiếu byte với
`evaluation/configs` lịch sử, validate public/oracle và router set. Plan khóa hash
input lịch sử, prompt/config, code và Git index; thay đổi sau chuẩn bị sẽ chặn
trước thao tác lab. Dùng interpreter `runs/batfish-venv/bin/python` đã xác nhận.

Runner giữ `runs/experiment.lock`, kiểm tra process runner khác, không thay quyền
lock root-owned: dùng descriptor chỉ đọc với Linux flock khi cần. Preflight chạy
syntax/load cô lập cho sáu candidate và ba cặp reference/fault. 61 unit/contract
tests đạt; lần gọi test đầu thiếu PYTHONPATH gây import error, đã chạy lại đúng
`PYTHONPATH=src`. Log ở `runs/dev-env-audit-v2-03-integration-checks-20261111-01/unit.log`.
Batfish ban đầu đang dừng; đã start lại container `a1-batfish` đúng image pin và
kiểm endpoint component versions, không tạo model/evaluation workload.

Integration có 14 lần chấm: bốn candidate phải chặn tại syntax/daemon_load mà
không deploy; hai structured BGP phải fail đúng `bgp_ipv4_activation` trên sáu
router với evidence và reset isolation; năm lần reference (gồm đối chứng sau
mỗi structured candidate); ba fault đã lưu phải fail đúng thuộc tính ở cả lab
và Batfish. Ngoài ra, runner gọi project lifecycle hai lần reset sixrouter với
reference hợp lệ, kiểm đủ chín container và ID thay mới rồi chấm reference bằng
evaluator. Các lifecycle command chỉ xác nhận hạ tầng, không được tính intent pass.

Sau mọi thao tác lab, `finally` thử cả destroy sixrouter và reset triangle3 về
static base. Summary chỉ pass khi đủ 14 assertion, restore thành công, code/input/
Git index không đổi và container khác/network/route host giữ nguyên. Không ghi
đè output, không retry tự động; thất bại đầu tiên và log được giữ. Kết quả thật
chưa có cho tới khi người dùng chạy lệnh sudo và báo hoàn tất.


## Kết quả integration thật và kết luận đối chiếu — 2026-11-11

Người dùng đã chạy Terminal sudo tại
`runs/dev-env-audit-v2-03-integration-live-20261111-01/` (13:48–13:58 +07).
**14/14 assertion đạt: sáu candidate fail, năm reference pass, ba fault bị bắt
đúng đích ở cả lab và Batfish. Không có bất đồng Batfish/lab.**

Summary gốc vẫn là `blocked`, `first_error=null`: không có lệnh lifecycle hay
lượt chấm nào thất bại ngoài các candidate/fault phải fail theo thiết kế. Điều
kiện cuối `code_unchanged=false` do runner tính nhầm hai file Containerlab tự sinh:
`labs/triangle3/clab-a1-triangle3/topology-data.json` và
`labs/sixrouter/clab-a1-sixrouter/topology-data.json`. Đối chiếu toàn bộ manifest
ngay sau chạy: không thêm/bớt path, chỉ hai hash metadata này đổi; toàn bộ source
thực, candidate, input lịch sử, oracle, prompt/config và Git index giữ nguyên.
Đây là lỗi kiểm tra fingerprint, không phải lỗi mạng hay kết quả model.

Giữ summary/log integration nguyên bản; review riêng tại
[review-before-fingerprint-fix.json](../../runs/dev-env-audit-v2-03-integration-review-20261111-01/review-before-fingerprint-fix.json)
và [verdict.json](../../runs/dev-env-audit-v2-03-integration-review-20261111-01/verdict.json).
Đã sửa fingerprint chỉ bỏ thư mục runtime `clab-*`; regression test vẫn xác nhận
sửa source topology làm hash thay đổi. 62 unit/contract tests đạt. Không chạy lại
lab sau bản sửa chỉ fingerprint, vì evaluator/lifecycle không đổi; kết luận dùng
đối chiếu độc lập bằng chứng thật, không sửa summary cũ thành pass.

| Case / method, round | Bước kiểm tra | Kỳ vọng | Kết quả thật | Evidence |
|---|---|---|---|---|
| vietnamese-dev_ospf_01-A2-r1 | syntax/daemon_load, không deploy | fail | fail, chặn trước lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/vietnamese-dev_ospf_01-A2-r1/result.json) |
| vietnamese-dev_ebgp_prefix_01-A2-r1 | syntax/daemon_load, không deploy | fail | fail, chặn trước lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/vietnamese-dev_ebgp_prefix_01-A2-r1/result.json) |
| vietnamese-dev_ebgp_prefix_02-A1-r2 | syntax/daemon_load, không deploy | fail | fail, chặn trước lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/vietnamese-dev_ebgp_prefix_02-A1-r2/result.json) |
| vietnamese-dev_ebgp_prefix_02-A2-r1 | syntax/daemon_load, không deploy | fail | fail, chặn trước lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/vietnamese-dev_ebgp_prefix_02-A2-r1/result.json) |
| reference-after-independent-reset | full evaluator reference | pass | pass, đủ syntax/Batfish/lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/reference-after-independent-reset/result.json) |
| structured-dev_ebgp_prefix_01-A1-r0 | lab BGP IPv4 activation + Batfish | fail | fail, activation thiếu trên 6/6 router | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/structured-dev_ebgp_prefix_01-A1-r0/result.json) |
| reference-after-structured-dev_ebgp_prefix_01-A1-r0 | full evaluator reference | pass | pass, đủ syntax/Batfish/lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/reference-after-structured-dev_ebgp_prefix_01-A1-r0/result.json) |
| structured-dev_ebgp_prefix_01-A2-r0 | lab BGP IPv4 activation + Batfish | fail | fail, activation thiếu trên 6/6 router | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/structured-dev_ebgp_prefix_01-A2-r0/result.json) |
| reference-after-structured-dev_ebgp_prefix_01-A2-r0 | full evaluator reference | pass | pass, đủ syntax/Batfish/lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/reference-after-structured-dev_ebgp_prefix_01-A2-r0/result.json) |
| reference-dev_ospf_01 | full evaluator reference | pass | pass, đủ syntax/Batfish/lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/reference-dev_ospf_01/result.json) |
| reference-dev_ebgp_prefix_02 | full evaluator reference | pass | pass, đủ syntax/Batfish/lab | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/reference-dev_ebgp_prefix_02/result.json) |
| fault-dev_ospf_01 | full evaluator, đúng thuộc tính fault ở lab + Batfish | fail | fail, phát hiện đúng thuộc tính ở cả hai tool | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/fault-dev_ospf_01/result.json) |
| fault-dev_ebgp_prefix_01 | full evaluator, đúng thuộc tính fault ở lab + Batfish | fail | fail, phát hiện đúng thuộc tính ở cả hai tool | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/fault-dev_ebgp_prefix_01/result.json) |
| fault-dev_ebgp_prefix_02 | full evaluator, đúng thuộc tính fault ở lab + Batfish | fail | fail, phát hiện đúng thuộc tính ở cả hai tool | [result](../../runs/dev-env-audit-v2-03-integration-live-20261111-01/fault-dev_ebgp_prefix_02/result.json) |

Hai candidate structured BGP: trực tiếp đọc `lab/0019`–`0022-command.json`:
IPv4 summary `{}`, running-config đã nạp có default BGP instance/AF và thiếu
activation, bgpd chạy, all summary cũng rỗng. Lab ghi `bgp_ipv4_activation=fail`
trên đủ sáu router; Batfish cũng fail. Exit 0/query `{}` không được dùng đơn lẻ.
OSPF candidate fail tại syntax daemon_load exit 2; ba self-neighbor candidate
fail tại daemon_load exit 13; cả bốn có `no_candidate_lab_deploy=true`.

Lifecycle độc lập: `lifecycle/six-reset-1/` và `six-reset-2/` đều exit 0;
`isolation.json` mỗi lần có đủ chín container, lần hai có ID hoàn toàn mới.
Reference ngay sau reset và sau từng structured candidate đều full evaluator pass.
Các summary Session được command log dẫn tới xác nhận hạ tầng; evaluator result,
FRR RIB/neighbor, Batfish và packet captures mới xác nhận intent. Đã kiểm 1.472
tham chiếu evidence trong các result, không thiếu file nào.

Restore: `restore/six-destroy/0001-command.json` và
`restore/triangle-reset/0001-command.json` đều exit 0, Session summary pass;
sixrouter được dọn, triangle3 về static base với smoke checks. Inventory trước/sau
xác nhận container khác, network Docker và route host giữ nguyên.

**Đủ căn cứ đóng audit sáu environment_error v2-03 theo evidence review.** Có thể
chuyển sang phân tích kết quả Qwen dev lịch sử, công bố riêng sai lệch grader và
replay. Không biến replay thành success rate mới hay suy kết quả những repair round
chưa sinh do pilot dừng sớm. ECMP/all_paths và coverage B0 ngoài sáu lỗi này vẫn giữ
các giới hạn đã công bố; chưa cho phép suy readiness của tập evaluation.
