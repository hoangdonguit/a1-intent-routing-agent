# Phân tích lỗi Qwen trên dev v2-03 — 2026-11-11

## Phạm vi và độ đầy đủ bằng chứng

Phân tích offline **48 trial Qwen = 8 ca × 3 phương pháp × 2 input mode**, mỗi
trial repeat 0; 153 lần sinh (structured 94, Vietnamese 59). Đã đọc AGENTS,
progress, [audit grader](dev-env-audit-v2-03.md),
[verdict integration](../../runs/dev-env-audit-v2-03-integration-review-20261111-01/verdict.json),
hai results/manifest và toàn bộ summary/record/request/raw-response/candidate
hiện có. Inventory dẫn xuất từng vòng, lỗi đầy đủ và feedback thực tế tại
[analysis.json](../../runs/dev-qwen-analysis-v2-03-20261111/analysis.json).
Không sửa artifact, prompt/config, oracle, model hay Git index; không gọi model,
chạy lab hoặc tập evaluation trong bước này.

Có đủ **153 request.json + 153 raw-response.json + 153 record.json**, 48 summary,
114 bộ candidate. 39 vòng không materialize candidate vì output gate chặn:
12 output bị cắt, 26 bị execution policy từ chối từ đầu `area`, một `advertise-lan`.
Không gán các vòng đó thành FRR syntax fail: chúng chưa tới FRR. Raw HTTP response
body được lưu trực tiếp; request.json là object API ngay trước gọi `/api/chat`,
hash khớp record ở cả 153 vòng. Không có packet capture HTTP hoặc chuỗi prompt
đã render đầy đủ bên trong server. Template text có trong 48 model-preflight
snapshots, rendered hash/token count trong record. Mô tả cách render/HTTP encode
lấy từ code/manifest, không giả là bản wire payload đã lưu. Feedback đọc trực tiếp
ở message cuối request vòng sau, không tái dựng để thay payload gốc.

## Tám ca, ba phương pháp trong từng mode

Mỗi ô: **trạng thái gốc · lỗi đầu→cuối · số lần sinh n · lý do dừng**; link tới
summary của chính trial. Đầu/cuối là lỗi quan sát đầu tiên theo thứ tự errors ở
round 0/round cuối; lỗi đồng thời khác có trong analysis.json. Các mã không ngụ ý
đó là nguyên nhân duy nhất.

- Trạng thái F=fail, P=pass, E=environment_error lịch sử.
- Dừng O=`one_pass_complete`; X=`repair_budget_exhausted`; P=`verified_pass`;
  E=`infrastructure_or_coverage_blocked`. n=6 nghĩa initial + 5 repair.
- NH: reachability/path fail; candidate có next hop không có đường resolve ở
  router liên quan (ví dụ R1 dùng 10.0.23.1), không phải lỗi JSON hay đổi IP.
- OW: FRR vtysh_parser từ chối OSPF `network <IP> <wildcard> ...`.
- OA/AD: execution policy từ chối `area` / `advertise-lan`; chưa chấm cú pháp FRR.
- BX: FRR từ chối BGP command, như `ebgp-multipath`, `ebgp-requires-ibgp`,
  `no auto-summary`; cụ thể theo stderr từng vòng.
- CUT: `done_reason=length`, eval_count=2048, output chưa hoàn chỉnh.
- BG: grader không parse `{}` BGP; OI: daemon_load OSPF instance bị gán nhầm
  environment_error; SL: wrapper reset báo lỗi load self-neighbor. Cả ba mã cần
  đọc chẩn đoán replay bên dưới. `—` là không có lỗi được ghi.

### structured (24 trial)

| Ca dev | B1 | A1 | A2 |
|---|---|---|---|
| dev_static_01 | [F · NH→NH · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_static_01-B1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_static_01-A1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_static_01-A2-0/summary.json) |
| dev_static_02 | [F · NH→NH · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_static_02-B1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_static_02-A1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_static_02-A2-0/summary.json) |
| dev_ospf_01 | [F · OA→OA · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ospf_01-B1-0/summary.json) | [F · OA→OA · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ospf_01-A1-0/summary.json) | [F · OA→OA · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ospf_01-A2-0/summary.json) |
| dev_ospf_02 | [F · OW→OW · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ospf_02-B1-0/summary.json) | [F · OW→OW · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ospf_02-A1-0/summary.json) | [F · OW→AD · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ospf_02-A2-0/summary.json) |
| dev_ebgp_prefix_01 | [F · BX→BX · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_01-B1-0/summary.json) | [E · BG→BG · n=1 · E](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_01-A1-0/summary.json) | [E · BG→BG · n=1 · E](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_01-A2-0/summary.json) |
| dev_ebgp_prefix_02 | [F · BX→BX · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_02-B1-0/summary.json) | [F · CUT→CUT · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_02-A1-0/summary.json) | [F · CUT→CUT · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_02-A2-0/summary.json) |
| dev_path_regression_01 | [F · NH→NH · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_path_regression_01-B1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_path_regression_01-A1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_path_regression_01-A2-0/summary.json) |
| dev_path_regression_02 | [F · NH→NH · n=1 · O](../../runs/dev-acceptance-v2-03/structured-pilot/dev_path_regression_02-B1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_path_regression_02-A1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/structured-pilot/dev_path_regression_02-A2-0/summary.json) |

### vietnamese (24 trial)

| Ca dev | B1 | A1 | A2 |
|---|---|---|---|
| dev_static_01 | [F · NH→NH · n=1 · O](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_static_01-B1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_static_01-A1-0/summary.json) | [F · NH→NH · n=6 · X](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_static_01-A2-0/summary.json) |
| dev_static_02 | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_static_02-B1-0/summary.json) | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_static_02-A1-0/summary.json) | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_static_02-A2-0/summary.json) |
| dev_ospf_01 | [F · OW→OW · n=1 · O](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ospf_01-B1-0/summary.json) | [F · OW→OW · n=6 · X](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ospf_01-A1-0/summary.json) | [E · OW→OI · n=2 · E](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ospf_01-A2-0/summary.json) |
| dev_ospf_02 | [F · OW→OW · n=1 · O](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ospf_02-B1-0/summary.json) | [F · OW→OA · n=6 · X](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ospf_02-A1-0/summary.json) | [F · OW→OA · n=6 · X](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ospf_02-A2-0/summary.json) |
| dev_ebgp_prefix_01 | [F · BX→BX · n=1 · O](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ebgp_prefix_01-B1-0/summary.json) | [F · BX→BX · n=6 · X](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ebgp_prefix_01-A1-0/summary.json) | [E · BX→SL · n=2 · E](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ebgp_prefix_01-A2-0/summary.json) |
| dev_ebgp_prefix_02 | [F · BX→BX · n=1 · O](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ebgp_prefix_02-B1-0/summary.json) | [E · BX→SL · n=3 · E](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ebgp_prefix_02-A1-0/summary.json) | [E · BX→SL · n=2 · E](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ebgp_prefix_02-A2-0/summary.json) |
| dev_path_regression_01 | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_path_regression_01-B1-0/summary.json) | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_path_regression_01-A1-0/summary.json) | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_path_regression_01-A2-0/summary.json) |
| dev_path_regression_02 | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_path_regression_02-B1-0/summary.json) | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_path_regression_02-A1-0/summary.json) | [P · —→— · n=1 · P](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_path_regression_02-A2-0/summary.json) |

Structured Qwen: 0 pass / 22 fail / 2 E trên 24 trial; Vietnamese: 9 pass / 11 fail /
4 E trên 24 trial. Chín pass Vietnamese là static_02 và hai path_regression, mỗi ca
cả ba phương pháp, đều pass ngay round 0. **Không có trajectory fail→pass** trong
pilot này. Đây không phải 48 bài toán độc lập; các phương pháp dùng cùng input,
A1/A2 thường có cùng output đầu, và chỉ một repeat mỗi ca.

### Sáu environment_error: giữ gốc, thêm chẩn đoán replay

| Mode / ca / method / round | Gốc | Replay evaluator đã sửa | Hệ quả quỹ đạo |
|---|---|---|---|
| structured / ebgp_prefix_01 / A1 / 0 | E, BG | fail: thiếu activation peer IPv4, đủ evidence trên 6 router | Dừng sau 1 lần sinh; còn tối đa 5 repair chưa quan sát |
| structured / ebgp_prefix_01 / A2 / 0 | E, BG | fail: như A1, replay riêng | Như A1 |
| Vietnamese / ospf_01 / A2 / 1 | E, OI | fail tại daemon_load, exit 2, default ospfd từ chối instance | Dừng sau 2 lần sinh; 4 repair chưa quan sát |
| Vietnamese / ebgp_prefix_01 / A2 / 1 | E, SL | fail tại daemon_load, exit 13, self-neighbor | Dừng sau 2 lần sinh; 4 repair chưa quan sát |
| Vietnamese / ebgp_prefix_02 / A1 / 2 | E, SL | fail tại daemon_load, exit 13, self-neighbor | Dừng sau 3 lần sinh; 3 repair chưa quan sát |
| Vietnamese / ebgp_prefix_02 / A2 / 1 | E, SL | fail tại daemon_load, exit 13, self-neighbor | Dừng sau 2 lần sinh; 4 repair chưa quan sát |

Đây là **trajectory dừng sớm do grader phân loại sai**, không phải kết quả fail
cuối sau đủ ngân sách với evaluator mới. Chỉ candidate đúng round được replay;
không đổi 6 E lịch sử thành 6 terminal fail để tính agent success. Evidence từng
replay tại [bảng integration](dev-env-audit-v2-03.md#kết-quả-integration-thật-và-kết-luận-đối-chiếu--2026-11-11).

## Chênh lệch input mode: tương đương yêu cầu, khác biểu diễn

Đối chiếu request round 0 trực tiếp: cả tám cặp có topology, địa chỉ và base_configs
**giống nhau**; structured gửi `specification`, bỏ intent; Vietnamese gửi `intent`
và fixed_asns riêng ở BGP. Không phải bản tiếng Anh và bản dịch tiếng Việt của cùng
một đoạn văn: đây là JSON specification so với diễn đạt tự nhiên. Bảng kiểm nội dung:

| Ca (tiền tố dev_) | Traffic/chiều đi trong cả hai payload | Giao thức và yêu cầu riêng | Bảo toàn/kết quả khác mode |
|---|---|---|---|
| static_01 | H1→H2 và H2→H1, đúng đường qua R1–R2 | static | Cả hai giữ IP/gateway, chỉ đổi routing; đều fail next hop |
| static_02 | H1→H3 và H3→H1, đúng đường qua R1–R3 | static | Cùng phạm vi; structured fail, Vietnamese pass cả 3 method |
| ospf_01 | H1↔H2, hai chiều khai riêng, qua R1–R2 | area 0, LAN, passive host, remote LAN OSPF, mọi cost=10 | Đủ ở cả hai; khác bước fail, không có mode pass |
| ospf_02 | H1↔H3, hai chiều khai riêng, qua R1–R3 | area 0, LAN, passive host, remote LAN OSPF; không fixed cost | Đủ ở cả hai; đều chưa qua syntax/policy cuối |
| ebgp_prefix_01 | H1→H2 và H2→H1; không ép đường cụ thể | eBGP mọi link router, ASN cố định, quảng bá H1/H2/H3, remote LAN học BGP | fixed_asns đúng cùng mapping; không có prefix bị cấm cụ thể |
| ebgp_prefix_02 | H1→H3 và H3→H1; không ép đường cụ thể | Như trên, cấm export LAN H2 qua mọi eBGP | structured deny_export_hosts=[H2] khớp câu cấm của Vietnamese |
| path_regression_01 | H1↔H2 qua R1–R2; giữ H3↔H2 qua R3–R2 | static; regression_indices=[2,3] tương ứng hai câu “Giữ kết nối nền” | Base giống nhau; structured fail traffic mới, regression vẫn pass; Vietnamese pass |
| path_regression_02 | H1↔H3 qua R1–R3; giữ H2↔H3 qua R2–R3 | static; regression_indices=[2,3] tương ứng hai câu giữ nền | Như trên |

Các path có “mọi đường chuyển tiếp khả dụng” trong Vietnamese khớp all_paths ở
structured; nguồn/đích, hướng, allowed protocols và mutable/fixed đều được truyền.
Không tìm thấy thiếu yêu cầu cụ thể ở tám cặp này. Kết luận là kiểm tra nội dung
thủ công kết hợp đối chiếu object, không phải chứng minh semantic equivalence tổng quát.
Không thấy lỗi hồi quy trong các check hồi quy đã thực thi của hai ca path; lỗi
structured nằm ở traffic mới, không nên gọi chung mọi fail là “regression fail”.
Một số route dư sai trong candidate pass không nằm trên traffic oracle yêu cầu;
pass không chứng minh mọi route sinh ra đều đúng.

Cả 153 request có cùng options: context 8192, output 2048, temperature 0, seed 539,
top_k 40, top_p 0.9, repeat_penalty 1.0, think=false; cùng schema output/system
prompt. Manifest và loaded-model snapshots xác nhận cùng Qwen3 4B Q4_K_M, digest
`0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`.
48 model-preflight template snapshot khớp hash
`40c21f34cf67d8c760ef72f8ad3ae5afad514299d4b06e91dd9a8d705af7b541`.

153/153 within_budget, API prompt_eval_count khớp tokenizer local, context thực
8192. Prompt token range structured 1188–3971, Vietnamese 1107–4585. **Không có
bằng chứng input bị cắt**, khác pilot legacy; đó không phải kết luận về mọi xử lý
nội bộ server chưa có trace. Có bằng chứng output bị cắt: 12/153 lần sinh, chỉ ở
structured BGP02 A1/A2 (mỗi trajectory 6/6 vòng), tất cả eval_count=2048 và
reason=length. Các mẫu chính:
[raw A1 round 0](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_02-A1-0/round-0/raw-response.json),
[record A2 round 5](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ebgp_prefix_02-A2-0/round-5/record.json).
Không có syntax/policy-prefix evidence cho các vòng bị gate CUT chặn; không suy
chúng đã áp đúng bộ lọc chỉ vì text có route-map.

16/16 bộ request đầu B1/A1/A2 giống nhau trong cùng ca/mode. Tuy nhiên **4/16 bộ
output đầu khác nhau**, đều ở BGP: B1 khác A1/A2 dù request/seed giống nhau;
A1 và A2 giống nhau. Ví dụ structured BGP02 B1 dừng stop ở 1942 token, A1/A2 length
ở 2048; structured BGP01 B1 sinh command bị FRR từ chối, A1/A2 thiếu activation.
Không biết cơ chế runtime nào gây khác biệt từ artifact; không được giả định
seed + temperature=0 bảo đảm output giống byte. Vì vậy chênh lệch mode còn trộn
biểu diễn/độ dài/biến thiên thực thi; một repeat chưa đủ quy cho ngôn ngữ.

## Lỗi model và quỹ đạo sửa

Riêng prefix policy: raw output structured B1 của BGP01 và BGP02 giống byte,
trong khi BGP02 thêm yêu cầu cấm export H2. Text cấu hình không có prefix-list/
route-map export để thực hiện yêu cầu này. Đây là thiếu sót quan sát từ output,
không phải kết quả check prefix: cả hai B1 bị FRR syntax chặn trước lab/Batfish.
Các vòng BGP02 CUT cũng chưa có kết quả semantic policy để kết luận. Không dùng
kết quả lỗi gieo của reference thay cho phép chấm candidate Qwen chưa được chạy.

153 round có lỗi đầu theo nhóm: 65 reachability/path, 34 FRR syntax, 39 output gate,
6 grader/lifecycle lịch sử, 9 pass. Đây là đếm round tương quan, không phải lỗi
độc lập hay phần trăm nguyên nhân nhân quả. Địa chỉ interface được giữ ở các mẫu
static dưới đây; lỗi là chọn next hop/resolve route. OSPF và BGP thường bị gate
sớm, nên các thuộc tính semantic downstream chưa được chấm, không mặc định là đạt.

| Mẫu | Thay đổi quan sát | Lỗi lặp/mới và giới hạn kết luận |
|---|---|---|
| structured static_01 A2, r0→r1→r5 | Chỉ thêm administrative distance `1` vào các static route | R1 vẫn dùng 10.0.23.1/10.0.23.2 ngoài các subnet trực tiếp của R1, không có route resolve tương ứng; reach/path vẫn fail. r1–r5 output giống hệt |
| Vietnamese static_01 A1, r0→r5 | Thay distance rồi thay next hop trên R3 ở r2/r3 | R1 vẫn giữ hop sai; R3 còn bị thay từ 10.0.13.1 thành 10.0.12.2 rồi 10.0.12.1 không trực tiếp nối R3; không sửa được end-to-end |
| structured ospf_02 A2, r0→r5 | r1 bỏ `area` khỏi các dòng network bị báo lỗi; r2 thêm `router ospf 1` và dòng `area`; r5 bỏ network/router-id | Wildcard network vẫn bị FRR từ chối r1; r2–r4 mắc output policy `area`; r5 phát sinh `advertise-lan` và passive cả link router. Không gọi việc bỏ dòng lỗi là sửa định tuyến thành công |
| Vietnamese ebgp_prefix_01 A2, r0→r1 | Sau feedback syntax cụ thể, bỏ `no auto-summary` và `ebgp-multipath` | Syntax cũ pass r1, nhưng self-neighbor 10.6.6.2 còn nguyên; load lab thất bại, grader cũ dừng trajectory. Replay mới bắt candidate fail ở daemon_load |
| structured ebgp_prefix_02 A1/A2, r0→r5 | Output vẫn thiếu phần đóng JSON; r1–r5 giống byte trong từng trajectory | Cả binary lẫn feedback lỗi “Incomplete/truncated generation” không làm output ngắn/hoàn chỉnh; chưa có candidate cho evaluator |

Artifact mẫu: [static A2 request r1](../../runs/dev-acceptance-v2-03/structured-pilot/dev_static_01-A2-0/round-1/request.json),
[OSPF A2 r5](../../runs/dev-acceptance-v2-03/structured-pilot/dev_ospf_02-A2-0/round-5/raw-response.json),
[BGP A2 feedback r1](../../runs/dev-acceptance-v2-03/vietnamese-pilot/dev_ebgp_prefix_01-A2-0/round-1/request.json).
Trong 20 trajectory hết ngân sách, **17 có output r1–r5 giống byte**. Không suy
mọi vòng repair vô ích trong trường hợp khác; ở mẫu này không có repair dẫn tới pass.

### Feedback có đúng hợp đồng không?

Đã kiểm toàn bộ **57 feedback A1 đều đúng literal `FAIL`**; A1 không nhận tool,
expected/observed hay solution trong user feedback. Trajectory pass dừng luôn,
không có message `PASS` cho một vòng sinh tiếp theo. A2 có **48 feedback** đúng
`status=fail` và errors với đúng sáu field device/property/expected/observed/
evidence/tool; khớp errors fail của vòng trước. 48/48 gửi hết lỗi available;
không bỏ bớt lỗi vì context, không observation nào bị cắt bởi giới hạn 1200 ký tự.
Chỉ giữ một evidence path/lỗi theo policy, cùng initial + latest candidate,
không toàn bộ lịch sử sửa. Đây là mất lịch sử có chủ đích, khác input truncation.

Lỗi syntax A2 nêu rõ router R1/R2/R3, command và line trong stderr: đủ để biết
điểm bị FRR từ chối, nhưng không dạy cú pháp thay thế. Lỗi output policy thường
`device=null`, observed chứa “R1: ...”; CUT chỉ có model_output/null, không nêu
router/thuộc tính mạng vì chưa parse hoàn chỉnh. Static semantic feedback gắn
H1/H2 reachability/path, có NO_ROUTE/traces Batfish nhưng không luôn định vị router
và next hop gốc sai. Vì vậy “có structured feedback” không đồng nghĩa chẩn đoán
đủ rõ nguyên nhân sửa; đó là giả thuyết chất lượng feedback cần thí nghiệm riêng.

Không thấy full oracle/reference solution được đưa vào initial payload hoặc
feedback: initial chỉ topology/base/public yêu cầu; A2 gửi các expected/observed
của check lỗi theo thiết kế, có thể chứa đích/đường/prefix kỳ vọng đã được giao
công khai. Không đánh đồng việc này với truyền toàn bộ oracle. Evidence path là
đường dẫn log local, không phải tool đọc file được cấp cho model. Không loại bỏ
các expected khỏi feedback trong phân tích này.

## Ba phát hiện và giả thuyết còn mở

1. **Output cap gây mất điều kiện tiên quyết để chấm** ở 12 vòng thuộc hai
   trajectory BGP02 structured. Hết output budget được API xác nhận; không phải
   suy từ text dài hoặc timeout. Chưa biết tăng cap có giúp cấu hình mạng pass.
2. **Sai cú pháp/ngữ nghĩa FRR lặp lại**, không chỉ JSON: 34 vòng bị FRR syntax
   chặn; 27 vòng bị policy từ chối command `area`/`advertise-lan` trước FRR.
   OSPF kiểu wildcard và command BGP không tồn tại trong môi trường được xác nhận
   bằng stderr, còn OSPF instance/self-neighbor có integration replay độc lập.
3. **Lỗi chọn next hop và sửa không tác động nguyên nhân**: static_01/static_02/
   path structured giữ hop không resolve, thêm distance không sửa lỗi; 17/20
   trajectory hết ngân sách lặp nguyên output r1–r5. Chênh lệch Vietnamese 9 pass
   so với structured 0 pass không chứng minh ưu thế ngôn ngữ: traffic tương đương,
   nhưng biểu diễn khác và biến thiên output ở cùng request đã được quan sát.

Còn mở: model có hiểu nhầm specification JSON hay chỉ mapping graph/IP; hướng dẫn
FRR cụ thể có giảm syntax fail; root-cause feedback có tốt hơn check-level feedback;
initial-plus-latest có làm mất bài học sửa trước; nguyên nhân khác output ở cùng
seed; và lỗi semantic nào sẽ lộ ra sau khi gỡ output/syntax gate. Không có dữ liệu
đủ để xếp các giả thuyết này thành kết luận nhân quả.

## Một thí nghiệm dev ưu tiên: chỉ tăng output budget

**Giả thuyết kiểm được:** thiếu budget output 2048 là nguyên nhân trực tiếp của gate CUT
ở structured BGP02 A1; tăng `num_predict` lên 3072 giảm CUT và cho phép đi tiếp
đến evaluator. Không giả thuyết rằng đây là cách sửa mọi lỗi Qwen hoặc sẽ đạt
intent. Chọn biến có bằng chứng trực tiếp nhất trước khi đổi prompt theo cảm tính.

- Hai case/method: **dev_ebgp_prefix_02 / A1** (mục tiêu bị CUT) và
  **dev_ebgp_prefix_01 / A1** (đối chứng BGP cùng topology, trước đó thiếu activation).
  Chỉ structured. A1 giúp giữ binary feedback, không trộn hiệu ứng đổi ngân sách
  chọn số lỗi A2. B1/A2 chưa thuộc thí nghiệm nhỏ này; B0/SyNET hoàn toàn ở ngoài.
- Hai nhánh: 2048 và 3072, cùng prompt cũ byte-exact; cùng model/digest, seed 539,
  sampling, topology/base/public input/oracle, evaluator đã sửa, timeout, context
  8192, tối đa 5 repair và lab sạch tuần tự. Một repeat/nhánh: **4 trajectory,
  tối đa 24 generation**; đây là diagnostic pilot, chưa đo hiệu ứng có CI.
- Cập nhật reserve output tương ứng với cap (metadata context_policy nếu ghi lại);
  ContextGuard thực tế dùng payload.options.num_predict. Không tăng context,
  không cắt input để nhét thêm output. Record context-budget block riêng nếu xảy ra.
- **Chạy lại nhánh 2048 bằng evaluator mới**, không lấy environment_error lịch sử
  làm đối chứng prompt. Nhánh 3072 chỉ đổi cap; fingerprint/manifest khóa evaluator
  và prompt giống nhau, khác settings được khai báo. Không sửa prompt hiện tại.
- Primary: round-0 done_reason/complete JSON và gate model_output; secondary:
  CUT ở từng vòng, syntax/daemon validity, lỗi semantic sau gate, final status,
  calls/tokens/time/context block. Báo hai case riêng, không coi các vòng là mẫu
  độc lập. Nếu CUT giảm nhưng mạng vẫn fail, chỉ xác nhận gỡ gate; nếu baseline
  không tái hiện CUT hoặc output đổi lớn từ đầu, ghi chưa cô lập được hiệu ứng,
  không công bố cải thiện do cap từ một repeat. Biến thiên cùng seed cần giữ raw.

### Lệnh đối chiếu CLI — chỉ đề xuất, chưa thực thi

Đã đọc argparse và chạy **chỉ `--help`** của `scripts/run_benchmark.py`.
CLI hiện **không có `--settings` hoặc `--num-predict`**: nó đọc cứng
`configs/experiment-v2.json`. Vì vậy hai lệnh dưới chỉ chạy đúng hai nhánh khi
chuẩn bị settings tương ứng ở bước được phép sau: baseline giữ file hiện tại;
nhánh treatment đổi duy nhất options.num_predict=3072 (và reserve metadata tương
ứng), rồi phục hồi byte-exact file settings sau thí nghiệm. Lượt phân tích này
không thực hiện thay đổi đó hoặc tạo prompt/config variant. Không giả có flag mới.

Các đường dẫn reference/fault evidence v2-03 dưới đây tồn tại, đúng layout CLI;
các thuộc tính BGP liên quan đã được kiểm lại bởi integration audit. Trước khi
thực chạy cần xác nhận dependency/runner và trạng thái lab hiện tại; quan sát
integration cũ không thay thế kiểm tra môi trường tại thời điểm chạy mới.

```bash
# Nhánh control: settings num_predict=2048, prompt cũ, evaluator hiện tại.
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo "$PWD/runs/batfish-venv/bin/python" "$PWD/scripts/run_benchmark.py" \
  --split dev --method A1 --case dev_ebgp_prefix_01 dev_ebgp_prefix_02 \
  --repeat 1 --input-mode structured \
  --reference-evidence "$PWD/runs/dev-acceptance-v2-03/references" \
  --fault-evidence "$PWD/runs/dev-acceptance-v2-03/faults/summary.json" \
  --out "$PWD/runs/dev-qwen-output-budget-2048-01"

# Chỉ sau khi được phép chuẩn bị settings 3072, giữ nguyên prompt/evaluator.
sudo "$PWD/runs/batfish-venv/bin/python" "$PWD/scripts/run_benchmark.py" \
  --split dev --method A1 --case dev_ebgp_prefix_01 dev_ebgp_prefix_02 \
  --repeat 1 --input-mode structured \
  --reference-evidence "$PWD/runs/dev-acceptance-v2-03/references" \
  --fault-evidence "$PWD/runs/dev-acceptance-v2-03/faults/summary.json" \
  --out "$PWD/runs/dev-qwen-output-budget-3072-01"
```

Đọc results.json, manifest.json, restore.json và từng request/raw/record/candidate
của cả hai output mới. Không resume v2-03, không dùng best-of/retry để chọn kết quả.
Coverage SyNET OSPF/BGP/renderer và ECMP/all_paths là giới hạn riêng; không dùng
chúng làm lý do chỉnh Qwen, không đụng 24 ca evaluation.
