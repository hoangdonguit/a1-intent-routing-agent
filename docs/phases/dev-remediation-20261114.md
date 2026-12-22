# Rà soát và khắc phục trên dev — 2026-11-14

## Chốt kiểm chứng lab sau continuation03 — 2026-11-14

**Đã kiểm đủ26/26candidate materialized:6pass,18fail,2environment_error;
không còn candidate chờ.** Tám reference và tám fault control của replay02
đạt yêu cầu. Continuation03 chỉ đánh giá identity BGP02/round-1 còn thiếu,
giữ nguyên25verdict cũ, không gọi model và không retry BGP01.

[Kết quả gộp JSON](../../results/dev-remediation-20261114/full-replay-summary.json)
và [CSV26candidate](../../results/dev-remediation-20261114/full-replay-candidates.csv)
đã đối chiếu đủ identity duy nhất với audit source. Đây là bộ cấu hình/round
từ dev diagnostics, **không phải26ca độc lập, không thay benchmark216lượt**.

| BGP candidate | Lab | Batfish | Property bất đồng | Trạng thái chung |
| --- | --- | --- | ---: | --- |
| BGP01/context12288, một repair từ source đóng băng | fail | pass | 17 | environment_error |
| BGP02/context12288, round-1 sau một repair | fail | fail | 5 | environment_error |

BGP02 có14peer được báo trong snapshot:10Established,4Active, cả14có
`peerState=Policy`, tổng prefix nhận0. Một số adjacency bắt buộc thiếu hoặc
không Established; lab thiếu các LAN được phép và cả hai traffic không tới
đích. Batfish cũng fail nhưng vẫn khác lab ở các property:
`R1:prefix:192.168.2.0/24`, `R1:prefix:192.168.3.0/24`,
`R5:prefix:192.168.2.0/24`, `R6:prefix:192.168.2.0/24`,
`traffic:0:reachability`. Hai tool cùng fail toàn report không có nghĩa chúng
đồng ý ở từng thuộc tính; combiner giữ error đúng quy tắc.

Đây là giới hạn mô hình hóa/bất đồng tool đi cùng cấu hình BGP không đạt intent,
không có bằng chứng Docker chết hoặc dependency mất. Không đổi error thành
pass/fail để xóa bất đồng; chưa có BGP candidate full pass trong lượt này.
Sáu candidate pass ở bảng replay02 có đủ syntax/Batfish/lab, giữ nguyên.

Restore03: six-destroy và triangle-reset đều exit0; summary lab cuối
`runs/triangle3/evidence/20261114T150634-029519+0700-reset/summary.json`
ghi **pass lúc15:06:51.558410 UTC+07**. Code, protected inputs và parent/source
hashes đều unchanged theo integrity03. Đây là bằng chứng tại thời điểm ghi nhận,
không xác nhận trạng thái máy sau đó.

`diagnostic_status=blocked`/exit2 của03 phản ánh verdict environment_error
được bảo toàn, trong khi `all_26_candidates_attempted=true`. **Scope kiểm tra
candidate đã kết thúc; không cần chạy lại launcher01/02/03.** Tổng số generation
mới vẫn48từ các diagnostic trước; toàn bộ replay gọi model0lần. Eval cũ và raw
model outputs giữ nguyên, không chọn best-of hoặc ghi đè.

Kết quả hiện tại hỗ trợ giữ các bản sửa diagnostics/policy/isolation và xác
nhận OSPF v4 có lab pass; chưa chứng minh prompt/settings mới tốt hơn tổng thể.
V1/v4 cap2048 đều3/8ca cuối đạt trong diagnostic, có regression static/path.
Không chọn v4 làm default chung. Công việc tiếp theo là calibration default
policy/peering FRR–Batfish và treatment dev theo giao thức, trước một campaign
mới; không tiếp tục sửa prompt từ eval đã xem. Chưa thực hiện các thí nghiệm
mới đó trong lượt chốt báo cáo này.

## Kết quả root replay02 — 2026-11-14

Đã qua **8/8 reference thật và8/8 fault control phát hiện đúng mục tiêu**.
Đã đánh giá **25/26 candidate materialized:6pass,18fail,1environment_error**;
còn BGP02/context12288/round-1 chưa bắt đầu do guard dừng ở bất đồng BGP01.
Các con số là candidate/round đã lưu, không phải25ca độc lập hay một đợt
benchmark B1/A1/A2 mới. Fault controls cố ý fail không nằm trong mẫu số25.

| Bộ cấu hình có đủ tool pass | Prompt | Round |
| --- | --- | --- |
| dev_static_02 | v1 | 0 |
| dev_path_regression_01 | v1 | 0 |
| dev_path_regression_02 | v1 | 0 |
| dev_ospf_01 | v4 | 0 |
| dev_ospf_02 | v4 | 0 |
| dev_path_regression_02 | v4 | 0 |

Như vậy hai ca OSPF v4 đã có bằng chứng lab thật; không chỉ syntax/Batfish.
Trong pilot v1/v4 cap2048, số ca cuối đạt vẫn3/8mỗi prompt, với regression
static02/path01 bù lại phần OSPF cải thiện. Các output BGP bị cắt không có
candidate để replay; vẫn là lỗi output của diagnostic tương ứng.

### BGP01: bất đồng thật, không phải lỗi readiness script

Candidate BGP01/context12288 qua syntax và Batfish nhưng **lab fail**.
14/14 đầu peer Established, cả14 có `peerState=Policy`, tổng prefix nhận0.
Candidate và running-config R1 không có policy import/export gắn neighbor;
phiên BGP lên không đồng nghĩa LAN được quảng bá/học đúng. Bằng chứng cho
thấy model đã bỏ policy khi viết lại cấu hình ngắn hơn, không phải timeout
Docker hoặc lỗi so tên property như replay01.

Lab thiếu15prefix bắt buộc và fail2reachability; Batfish lại cho pass.
**17property_id bất đồng** được giữ nguyên, nên combiner trả
`environment_error` đúng quy tắc. Không đổi thành pass theo Batfish, không đổi
nhãn raw thành fail để xóa disagreement. Tăng thời gian hội tụ không có bằng
chứng giải quyết thiếu policy; syntax pass vẫn chưa chứng minh định tuyến đúng.
Kết quả này thay phần kỳ vọng từ diagnostic Batfish-only: BGP01 **chưa pass toàn ca**.

Restore02: six-destroy exit0, triangle reset exit0, summary
`runs/triangle3/evidence/20261114T144942-208269+0700-reset/summary.json`.
Đây là kết quả ghi nhận lúc14:49, không xác nhận trạng thái lab sau đó.

Audit: [replay-02-audit.json](../../results/dev-remediation-20261114/replay-02-audit.json),
[25candidate verdicts](../../results/dev-remediation-20261114/replay-02-candidates.csv).
Raw02 và kết quả eval216lượt vẫn nguyên vẹn.

### Chạy nốt đúng một candidate, không lặp25verdict

Đã chuẩn bị `prepared-remainder-03/plan.json` và driver riêng, khóa đúng
BGP02/context12288/round-1 chưa được đánh giá. Giữ cả pass/fail/environment_error
của25identity cũ, không retry BGP01. Tái dùng8reference/8fault của cùng replay
với code/data/evidence hashes giống hệt; trước candidate vẫn query readiness
Batfish mới và reset lab sạch, kiểm hội tụ/path rồi restore như evaluator chung.
Không coi kết quả controls quá khứ là bằng chứng lab hiện đang hoạt động.

```bash
bash runs/dev-remediation-20261114-01/run-lab-in-terminal-03.sh
```

Chỉ tối đa1candidate, không gọi model. Output `lab-replay-v4-03/`; log và exit
`lab-replay-03.*` trong thư mục cha. Không ghi đè02. Nếu kết quả mới cũng bất
đồng, giữ error; không chạy lại cho đến khi nhận kết quả thuận lợi.
Đã kiểm plan offline và xác nhận plan đổi sang retry identity BGP01 bị từ chối
trước khi tạo output hoặc đòi root. [Plan review](../../results/dev-remediation-20261114/replay-03-plan-review.json).
Phiên công cụ vẫn yêu cầu mật khẩu sudo nên bước này cần Terminal.

## Cập nhật root replay01 và bản sửa02

Người dùng đã chạy launcher đầu. **Exit2, blocked ở fault readiness
dev_static_01, chưa đánh giá candidate nào trong26bộ đã khóa.** Hai dòng
`pass: verification reset isolation` trong Terminal là hai lần reset trước
reference/fault, không phải kết quả model.

Reference static01 đạt đủ tool thật. Fault xóa route trả **fail đúng ở cả
lab và Batfish**: lab dùng `property=intent.reachability` kèm
`property_id=traffic:0:reachability`; Batfish dùng canonical ID cho cả property
và property_id. Driver replay mới do Codex thêm đã so trực tiếp property ở
cả hai tool, nên assertion báo sai dù fault đã được phát hiện. Đây là lỗi
orchestration của driver, không phải bằng chứng FRR/model hoặc lab không hoạt động.

Đã sửa readiness dùng canonical property_id cho traffic, giữ mapping OSPF
native và ràng buộc device/evidence/status. Chỉ có
`scripts/dev_remediation_pilot.py` đổi hash trong code freeze; syntax/Batfish/lab
grader, benchmark/oracle, model outputs và settings không đổi. Thêm terminal
logging REFERENCE/FAULT/REPLAY/BLOCKED và candidate counts/summary path.

**112 unit/contract tests đạt**, gồm fixture nhỏ từ output thật và orchestration
mocked kiểm tra đi qua hai fault controls rồi restore. Replay offline assertion
trên evidence thật khớp một finding ở mỗi tool; không gọi đó là lần lab mới và
không sửa `assertion_pass=false` trong raw01. Audit riêng:
[replay-01-audit.json](../../results/dev-remediation-20261114/replay-01-audit.json).

Restore01: six-destroy exit0, triangle-reset exit0, evidence cuối
`runs/triangle3/evidence/20261114T141347-741938+0700-reset/summary.json`.
Đây là bằng chứng tại thời điểm đó, không xác nhận lab hiện tại ở mọi thời điểm.

Freeze mới `replay-source-02/` liên kết cùng candidate/raw inputs, có parent
plan hash và delta trước/sau; không chỉnh freeze01 để resume. **Lệnh hiện hành:**

```bash
bash runs/dev-remediation-20261114-01/run-lab-in-terminal-02.sh
```

Output `lab-replay-v4-02/`, log `lab-replay-02.console.log`, exit code
`lab-replay-02.exit-code`. Tất cả nằm trong `runs/dev-remediation-20261114-01/`.
Không gọi model, không ghi đè lượt01. Sudo từ phiên công cụ vẫn yêu cầu mật khẩu
nên cần nhập tại Terminal. Các số liệu diagnostic/model bên dưới giữ nguyên;
chưa có full candidate lab verdict mới.

## Kết quả cuối của lượt xử lý

Đã sửa diagnostics/policy/isolation, kiểm chứng offline và chạy **48 call
Qwen local** trong bốn diagnostic có provenance riêng. **Chưa có intent pass
mới được chứng nhận đủ tool**, vì lab replay cần root và máy yêu cầu mật khẩu
sudo tại lần kiểm 14:07:14 UTC+07. Không thay 35pass/178fail/3error của eval cũ.

- V4/cap2048/context8192: full syntax cuối **4/8 → 6/8** so với control v1,
  nhưng qua Batfish vẫn **3/8 → 3/8**. Static/path có regression, không chọn v4
  làm default chung chỉ vì cải thiện OSPF.
- BGP recipe mới cần đủ output/context: cap3072 sinh JSON đầy đủ, nhưng lần sửa
  cần8333token vượt context8192. Model đã thực sự nạp context12288 trong follow-up.
- Ở follow-up context12288/cap3072, hai bộ BGP cuối đều qua full FRR syntax;
  **BGP01 qua Batfish**, BGP02 còn fail prefix policy. Đây là hai diagnostic
  khác kiểu nguồn, không phải hai lượt benchmark độc lập hoặc full intent pass.
- **108 unit/contract tests, 11 probe FRR assertion, 8 reference dev
  syntax/Batfish đạt**; neutral explicit-policy Batfish probe không warning.
- Đã chuẩn bị một root replay mới gồm **26 candidate materialized** của các
  đợt v4, cả đầu/cuối và cả lỗi; không best-of, không gọi model lại.

[JSON tổng hợp](../../results/dev-remediation-20261114/summary.json) và
[CSV từng nhánh](../../results/dev-remediation-20261114/trials.csv) giữ cả nhánh
dở do context chặn, tách `trajectory_complete` và `source_kind`.

| Đợt | Scope | Call thực | Trạng thái diagnostic |
| --- | --- | ---: | --- |
| v1/v3, cap2048/context8192 | 8dev × 2prompt | 16 | Chặn coverage sau10/16nhánh |
| v1/v4, cap2048/context8192 | 8dev × 2prompt | 26 | Hoàn tất16/16nhánh |
| v1/v4, cap3072/context8192 | 2BGPdev × 2prompt | 3 | 1nhánh hoàn tất, 1nhánh có r0 rồi chặn trước sửa; 2 chưa chạy |
| v4, cap3072/context12288 | BGP01 frozen one-repair + BGP02 initial/one-repair | 3 | Hoàn tất2nhánh, không có control v1 cùng context |

`completed` ở bảng này là hoàn thành scope diagnostic, không phải pass toàn ca.
Không gộp tỷ lệ giữa các đợt khác settings hoặc các source_kind khác nhau.

## Phạm vi và nguyên tắc

Thực hiện theo yêu cầu rà soát và xử lý sau báo cáo Vietnamese. Giữ nguyên
campaign evaluation đã hoàn tất; không đổi benchmark, oracle, reference config,
model, seed, temperature, context hoặc output budget. Default prompt vẫn v1.
Prompt treatment v3 là giả thuyết từ lỗi dev cũ và probe grammar trung tính,
không chứa địa chỉ/ASN/route lời giải của bất kỳ ca benchmark nào.

Đây là thí nghiệm phát triển, không phải một campaign B1/A1/A2 chính thức mới.
Hai phiên bản prompt nhận cùng public input/settings; mỗi nhánh một lần sinh
đầu và tối đa một sửa A2 nếu đã quan sát lỗi candidate. Một repeat chỉ cho nhận
định thăm dò; không suy thành tỷ lệ pass độc lập trên evaluation.

## Các thay đổi đã thực hiện

### Phân biệt lỗi đầu ra và giữ vị trí câu lệnh

`ModelOutputError` bổ sung category `output_contract`, `execution_policy`,
`protocol_scope`, cùng device/line/statement khi xác định được. Agent dùng
finding có cấu trúc thay vì chỉ chuỗi chung ở `device=null`. A1 vẫn chỉ nhận
literal `FAIL`; các trường mới chỉ giúp A2 biết chính xác vị trí lỗi đầu ra.
Không sửa hoặc cứu JSON bị cắt, không tự viết lại cấu hình LLM.

Cho phép token đầu dòng `area` qua execution gate sau khi probe FRR xác nhận
dạng `area <id> stub` hợp lệ. Dạng bare `area <id>` vẫn bị FRR thật từ chối.
Cho qua policy không đồng nghĩa syntax pass. Không cho phép `border-gateway`,
shell/exec/do hoặc các giao thức ngoài phạm vi.

### Feedback FRR sát lỗi quan sát hơn

Syntax checker giữ nguyên return code/stdout/stderr và evidence command;
bổ sung rejected statement/line từ diagnostic FRR. Khi daemon thực sự báo
self-neighbor, thêm ánh xạ neighbor đó tới interface/IP local của topology.
Đặt thông tin này trước transcript dài để không mất command lỗi khi bounded
feedback lấy đoạn đầu. Không suy route đáp án hoặc thêm lệnh khắc phục từ reference.

Parser và daemon load vẫn là hai kiểm tra riêng; tiêu chí syntax pass không đổi.

### Guard reset giải thích được biến động host

Thêm `isolation_changes` dùng chung cho lab triangle3 và sixrouter. So sánh
route theo multiset JSON: thứ tự liệt kê không phải thay đổi trạng thái, nhưng
metric, flag `linkdown`, gateway, interface và cả số lần xuất hiện vẫn được giữ.
Lưu rõ outside changes của containers/networks/host_routes.

Không bỏ kiểm tra route host, không tự bỏ qua Wi-Fi, không thay route/driver
hoặc thiết lập host. Replay offline ba snapshot environment_error của campaign
cũ vẫn bị chặn, và đều chỉ rõ `host_routes` thay đổi. Điều này không chứng minh
ai gây ra biến động hoặc guard đã được kiểm chứng trong một lần reset mới.

### Prompt v3 dùng grammar dương và cách đọc endpoint

[frr-system-v3-positive-grammar.txt](../../prompts/frr-system-v3-positive-grammar.txt)
chỉ ra dạng lệnh static/OSPF/eBGP hợp lệ, giữ interface/base và cách chọn địa chỉ
ở đầu remote của link. Dùng placeholder, không liệt kê danh sách lệnh sai như
pilot v2 trước đây. Không đổi topology representation cùng lúc, nhằm giữ phép
so sánh chỉ khác system prompt.

SHA-256 v3: `9885e1ad7b6a9e93cb22bb3c167fdbf30104837b38e921dd29f991e03ab03490`.
Đăng ký ở `prompts/variants.json`, hỗ trợ `--prompt-version` trong runner;
v1/v2 byte-exact và v1 default giữ nguyên. Đây chưa phải lựa chọn thắng cuộc.

## Kiểm chứng đã hoàn tất trước khi sinh model

- **107 unit/contract tests đạt** sau khi bổ sung kiểm tra location, route drift,
  feedback bounding, dev-only payload và partial evidence. Đây là test offline.
- **10/10 assertion probe FRR thật đạt**: 5 cấu hình hợp lệ qua cả parser và
  daemon load; 5 cấu hình lỗi bị từ chối, gồm wildcard OSPF, bare area,
  numbered process, self-neighbor và keyword neighbor sai.
- Probe dùng FRR image pin trong container `--network none`, không dùng route
  hoặc network namespace của host. Container đang có trước/sau không đổi.
- **8/8 reference dev đạt syntax + protocol scope + Batfish thật**. Chưa gọi
  đó là full reference readiness mới vì chưa có lab reset/convergence mới.
- Hash 1.845 artifact nguồn được lưu trong báo cáo Vietnamese chính thức còn
  nguyên, gồm summary, record và raw response được dùng thống kê.

Evidence local:

```text
runs/dev-remediation-20261114-01/grammar/summary.json
runs/dev-remediation-20261114-01/references/summary.json
runs/dev-remediation-20261114-01/prepared/plan.json
```

## Pilot v3: dừng đúng coverage guard

Run `pilot/` đã dừng sau **10/16 nhánh, 16 lần sinh**. Source/code/protected
fingerprints và container inventory đều giữ nguyên tại lúc kết thúc. Hai ca
OSPF của v3 qua FRR+Batfish (OSPF01 sau một sửa), nhưng Static01 vẫn sai path.

Tại BGP01/v3 r0, syntax checker đạt trên cả sáu router và Batfish trả các
route/traffic checks đạt, nhưng **initIssues/parseWarning không rỗng**:
`no bgp ebgp-requires-policy` hợp lệ trong FRR 10.7.1 nhưng parser Batfish pin
không nhận. Kết quả giữ `environment_error`, không là pass và không được gửi
cho model như một lỗi cần sửa. Sáu nhánh chưa bắt đầu không được giả có kết quả.

Đã đối chiếu adapter: chỉ có hai phép chuẩn hóa lexical cũ `exit`/`no shutdown`.
Không thêm phép xóa `no bgp ebgp-requires-policy`, không đổi parser, không bỏ
warning và không thay kết quả v3 để làm đẹp số liệu.

## Biến thể v4 tương thích policy tường minh

[frr-system-v4-explicit-policy.txt](../../prompts/frr-system-v4-explicit-policy.txt)
giữ nguyên phần static/OSPF của v3, đổi grammar BGP sang khai báo route-map
import/export và gắn vào peer. Policy vẫn phải thỏa ràng buộc prefix công khai;
không chỉ permit-all bất kể intent. Không dùng knob mà Batfish chưa mô hình hóa.

SHA-256 v4: `a56b9f627d9517176c6c668f4a8d5f1383dfd526583ca61832cf048ce08bb165`.
Probe FRR mới **11/11 assertion đạt** (6 positive, 5 negative). Probe trung tính
với explicit policy trên Batfish thật có **0 initIssues, 0 parseWarning** tại
`runs/dev-remediation-20261114-01/batfish-policy-grammar/report.json`.
Unit/contract suite sau bổ sung v4: **108 tests đạt**.

v4 là thí nghiệm phát triển mới, không retry terminal error v3. Có control v1
mới trên cả tám dev; không lấy các lượt tốt hơn của v3 để thay control hoặc
chọn best-of. Freeze delta chỉ thêm prompt v4, CLI chọn treatment và probe
policy; grading/normalizer và generation settings giữ nguyên giữa hai đợt.

## Pilot model v4 và kiểm chứng lab

Plan mới khóa đúng 8 dev × v1/v4, input Vietnamese, settings gốc; tối đa 32 lần gọi
model (16 lần đầu + tối đa 16 lần sửa). Initial payload chỉ khác system prompt.
Mỗi call có exact tokenizer preflight, đối chiếu token API và context thực.
Syntax fail không tới Batfish; tool environment_error không dùng làm feedback
và dừng trước generation tiếp theo. Không resume/retry hoặc chọn best-of.

Sinh và chấm bước syntax/Batfish tại:
`runs/dev-remediation-20261114-01/pilot-v4/`. **Hoàn tất16/16nhánh,26call.**
Khi hai bước đạt nhưng chưa có lab, record giữ `environment_error` với
`gate=lab_not_run`, không phải intent pass.

| Ca dev | V1 cuối: FRR / Batfish | V4 cuối: FRR / Batfish |
| --- | --- | --- |
| static01 | pass / fail | pass / fail |
| static02 | pass / pass | pass / fail |
| ospf01 | fail / chưa chạy | pass / pass |
| ospf02 | fail / chưa chạy | pass / pass |
| ebgp_prefix01 | fail / chưa chạy | chưa chạy: JSON bị cắt |
| ebgp_prefix02 | fail / chưa chạy | chưa chạy: JSON bị cắt |
| path_regression01 | pass / pass | pass / fail |
| path_regression02 | pass / pass | pass / pass |

Mỗi nhánh tối đa một sửa. Bốn response v4 BGP đều `done_reason=length`,2048token.
Không coi “chưa tới syntax” là syntax đã kiểm và fail. Không có bằng chứng
v4 tốt hơn tổng thể; đây là lý do giữ default v1 và không chạy eval mới.

Máy hiện cho truy cập Docker và Ollama loopback, nhưng `sudo -n true` yêu cầu
mật khẩu. Lab lifecycle và packet capture của evaluator cần root; không thay
luồng đó để bỏ guard quyền. Bước replay đã được triển khai trong
`scripts/dev_remediation_pilot.py verify`: chạy lại 8 reference và 8 fault controls
đủ tool trước, sau đó kiểm tất cả candidate đã lưu bằng evaluator chung, không
gọi model. Hai topology tuần tự; finally thử destroy sixrouter và reset triangle3.
Mọi error/restore lỗi giữ trong summary, không đổi kết quả nguyên thủy.

Launcher đã chuẩn bị cho root replay v4:

```bash
bash runs/dev-remediation-20261114-01/run-lab-in-terminal-02.sh
```

Nhập mật khẩu sudo trực tiếp Terminal. Output mới:
`runs/dev-remediation-20261114-01/lab-replay-v4-02/`; log và exit code02 ở thư mục
cha. Launcher từ chối output/log đã có; không tự xóa hoặc retry. Runner kiểm
hash plan/source trước khi apply lab. Replay là audit candidate đã sinh, không
được tính thành lần sinh model mới hoặc ghi đè record của diagnostic.

## Giới hạn và bước tiếp theo

### Follow-up output budget có bằng chứng mới

Ở recipe v4 có policy tường minh, cả hai lần sinh của BGP01 chạm đúng 2048
output tokens, `done_reason=length`, JSON chưa đóng. BGP02 r0 cũng ghi nhận
cùng lỗi. Đây là **bằng chứng mới trên dev với một recipe khác**; đợt eval v1
cũ vẫn không có length stop. Không hồi tố kết luận cap của campaign cũ.

Đã chuẩn bị follow-up riêng đúng hai ca BGP dev × v1/v4, một repeat, tối đa
một sửa A2; `num_predict=3072`, reserve 3072, context vẫn 8192. Hai prompt
trong follow-up có cùng settings mới. Payload initial/repair đều phải qua
exact context guard; không tăng context hoặc cắt input để ép chạy.
Driver local/hash trong `runs/dev-remediation-20261114-01/budget-pilot.py`;
kết quả sẽ ghi riêng `pilot-v4-3072/`, không thay thế các output 2048 thất bại.
Đây là diagnostic khả năng sinh đủ cấu hình, không phải CI về lợi ích budget.

Root replay dùng một audit freeze mới liên kết **tất cả candidate materialized**
của các đợt v4 2048/3072/context12288, giữ label nguồn và settings từng đợt;
không chọn candidate
tốt nhất theo ca. Trước sudo, launcher đối chiếu hash toàn bộ source đã liên
kết; evaluator vẫn dùng cùng syntax/Batfish/lab và restore. Không gọi model.

### Kết quả3072/context8192: lỗi context được giữ nguyên

Chỉ có3call trước khi dừng: v1/BGP01 hai call vẫn syntax fail; v4/BGP01 r0
sinh đủ JSON2799outputtoken, `done_reason=stop`, nhưng policy chặn
`prefix-list PL-ALLOWED seq 5 permit 192.168.1.0/24` tại R1/dòng34 (thiếu `ip`).
Trước lần sửa, local guard không chứa nổi initial + candidate + một lỗi quan
sát được + reserve. Không có call sửa được lén thực hiện, không bỏ history,
không thay kết quả thành pass. Hai nhánh BGP02 của đợt này chưa chạy.

### Diagnostic context12288 có đối chứng preflight

Giữ nguyên source BGP01/v4/3072 r0, dùng chính structured finding hiện có,
không sửa config hoặc feedback bằng tay. Cùng prompt/messages cho đối chứng
8192 và treatment12288 có cùng rendered SHA và5197inputtoken:
5197 +3072reserve +64margin = **8333**, vượt8192 nhưng nằm trong12288.
Đối chứng không gọi model vì preflight đã chặn. Treatment giữ cap3072,
tokenizer/model/temperature/seed; actual loaded context **12288** được API
xác nhận sau cả ba call. KV estimate trong plan là 1.811.939.328byte, chỉ là
ước lượng; không gọi đó là VRAM thực đo. Loaded-model snapshots giữ số đo thật.

| Nhánh | Call mới | Output tokens | FRR cuối | Batfish cuối |
| --- | ---: | --- | --- | --- |
| BGP01, một A2 repair từ source đóng băng | 1 | 1367 | pass | pass |
| BGP02, initial + một A2 repair | 2 | 2298 →1974 | pass | fail |

BGP01 `round-0` ở thư mục mới là **một lần sửa**, không phải một lần sinh đầu
benchmark. BGP02 lần đầu bị policy chặn; sau sửa qua parser/load/scope nhưng
Batfish vẫn phát hiện prefix192.168.2.0/24 bị cấm xuất hiện ở R1/R5/R6, đồng
thời các prefix được phép192.168.1.0/24 và192.168.3.0/24 thiếu ở nhiều router;
traffic H3→H1 không có route. Đây là lỗi semantic prefix filtering thật trong
mô hình Batfish, chưa phải kết luận lab. Không thêm vòng ngoài scope đã khóa.

Evidence: `pilot-context12288/*/round-*/record.json`, raw responses,
`loaded-models.json`, `verification/batfish/report.json`; plan và source/hash
tại `prepared-context12288/plan.json`. Không dùng một lần sửa thành công để
tuyên bố A2 luôn tốt hơn B1 hoặc context lớn giải quyết được mọi intent.

### Bước root replay còn thiếu

Audit freeze `runs/dev-remediation-20261114-01/replay-source/` đã đối chiếu
request SHA, context thực, raw response ↔ candidate bytes và fingerprint
code/data. Gồm20nhánh có record (cả nhánh dở) và26candidate materialized;
output bị cắt/policy chặn không có candidate an toàn thì không apply lab.
Run v3 giữ coverage error riêng, không dùng làm candidate thay thế trong v4.
All-source hash guard của launcher đã kiểm được trước khi bàn giao.

`root-access-final.json` ghi sudo yêu cầu mật khẩu lúc14:07:14 UTC+07.
Chưa có root lab result mới, chưa xác nhận Established/Full/hội tụ/path/ECMP
bằng lab cho các candidate này. Sau mật khẩu, replay chạy8reference +8fault
controls bằng evaluator đủ ba tool trước26candidate; hai topology tuần tự và
finally restore. Completion của replay cũng không đồng nghĩa mọi candidate pass.

Chưa khảo sát model lớn hơn; không cài/tải dependency hoặc model mới. Sau
replay đủ readiness, hướng tiếp theo là full dev trajectories B1/A1/A2 và
phân tích feedback semantic cho prefix policy. Static/path cần treatment riêng
trên dev vì thêm grammar chung đã gây regression; không chọn best-of per-case
hoặc sửa prompt từ eval. Chưa chọn v4/3072/12288 làm mặc định chung.
Kết quả cũ 216 lượt vẫn là kết quả phiên bản đã freeze. Nếu sau này chạy lại
24 eval đã xem, phải ghi rõ là tập đã biết, không tuyên bố kiểm định độc lập mới.

Không commit/push hoặc thay Git index trong bước này.
