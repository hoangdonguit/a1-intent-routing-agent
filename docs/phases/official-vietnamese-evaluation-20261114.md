# Báo cáo kết quả Vietnamese sau khôi phục mất điện — 2026-11-14

## Kết luận và phạm vi

Đợt Vietnamese đã hoàn tất **216/216 lượt, 35 pass (16,20%), 178 fail,
3 environment_error**. Restore về lab triangle3 static base sạch đạt lúc
**07:14:27 ngày 2026-11-14, UTC+07**. Đây là thời điểm bằng chứng được ghi,
không phải xác nhận trạng thái dịch vụ ở mọi thời điểm sau đó.

Kết quả hiện tại chưa chứng minh vòng sửa cải thiện khả năng đáp ứng intent.
Hai agent mỗi nhánh hơn one-pass một lượt pass, nhưng tất cả lượt pass đều
đạt ngay lần sinh đầu; **không có fail → pass trong vòng sửa**. Agent dùng
nhiều token và thời gian hơn đáng kể. Không nên trình bày chênh lệch một lượt
này như hiệu quả của feedback.

Phạm vi: 24 ca evaluation × 3 repeat × B1/A1/A2, input mode `vietnamese`.
**Không bao gồm B0 SyNET hoặc kết quả structured**. Đây là báo cáo tình hình
và phân tích artifact của một campaign, không thay báo cáo cuối toàn đồ án.

## Nguồn, phục hồi và cách kiểm tra

- Run cuối: `runs/evaluation-official-vietnamese-power-continuation-01/`.
- Completion: `runs/vietnamese-power-recovery-20261113-01/completion.json`:
  `completed=216`, `expected=216`, `complete=true`, `restore_pass=true`.
- Restore: `runs/triangle3/evidence/20261114T071410-110248+0700-benchmark-experiment-final-restore/summary.json`:
  `status=pass`, source files unchanged. Direct-link smoke không thay intent check.
- Đối chiếu `results.json` với toàn bộ 216 `summary.json` trong run cuối;
  đủ identity `(case_id, method, repeat)` duy nhất, không đếm thư mục preflight
  hoặc dòng “verification reset isolation” thành một lượt pass.
- Đọc **811 record và 811 raw response** theo danh sách `rounds` trong summaries.
  Một số đường dẫn trỏ về `evaluation-official-vietnamese-independent-02`, là
  artifact giữ lại từ đợt trước; không chỉ glob round trong continuation rồi bỏ
  mất chúng. Bảo toàn trial dở do mất điện theo audit của recovery, không gộp
  các vòng dở vào quỹ đạo hoàn tất.
- Controls lịch sử mà manifest dẫn tới: reference **24/24 pass** tại
  `runs/evaluation-controls-official-01/references/summary.json`; fault controls
  **24/24 assertion_pass** tại `runs/evaluation-controls-official-01/faults/summary.json`.
  Chúng hỗ trợ tính khả thi của bài toán/bộ chấm, không chứng minh mọi góc cạnh
  evaluator đều hoàn hảo hoặc thay thế evidence từng candidate.

Model `qwen3:4b-instruct-2507-q4_K_M`, prompt `frr-system-v1`, SHA-256
`761babde30e5a758987c5f7421d094e00abebc3aec624079b01a14d2cba781dc`.
Settings: temperature 0, seed 539, context 8192, output cap 2048, think false;
tối đa 5 lần sửa sau lần đầu. System prompt tiếng Anh, intent tiếng Việt,
kèm topology và base configs; không phải chỉ đưa một câu tiếng Việt trần.

Số liệu có thể tái tạo offline, không gọi model/lab:

```bash
python3 scripts/report_vietnamese_completed.py \
  --run runs/evaluation-official-vietnamese-power-continuation-01 \
  --out results/official-vietnamese-20261114
```

Output: [summary.json](../../results/official-vietnamese-20261114/summary.json)
và [trials.csv](../../results/official-vietnamese-20261114/trials.csv).
JSON lưu hash các manifest, summaries, records, raw responses được đọc; không
sao chép raw configs/response vào Git. Cần raw run local để chạy lại phân tích.

## Kết quả đáp ứng intent

| Phương pháp | Lượt | Pass | Fail | Environment error | Pass / tất cả lượt |
| --- | ---: | ---: | ---: | ---: | ---: |
| B1 one-pass | 72 | 11 | 61 | 0 | 15,28% |
| A1 PASS/FAIL | 72 | 12 | 59 | 1 | 16,67% |
| A2 structured errors | 72 | 12 | 58 | 2 | 16,67% |
| Tổng | 216 | 35 | 178 | 3 | 16,20% |

Environment error giữ riêng, không đổi thành fail định tuyến. Nếu chỉ mô tả
các lượt chấm được: B1 11/72, A1 12/71 (16,90%), A2 12/70 (17,14%);
tổng 35/213 (16,43%). Không dùng các mẫu số khác nhau này để khẳng định agent
tốt hơn; so sánh chính dùng mẫu số cố định và công bố error.

| Nhóm tác vụ | Lượt | Pass | Fail | Environment error |
| --- | ---: | ---: | ---: | ---: |
| Static | 54 | 9 | 43 | 2 |
| OSPF | 54 | 8 | 46 | 0 |
| eBGP/prefix | 54 | 0 | 54 | 0 |
| Path/regression | 54 | 18 | 35 | 1 |

| Chỉ số | B1 | A1 | A2 |
| --- | ---: | ---: | ---: |
| Full FRR syntax pass, lần đầu /72 | 38 | 39 | 39 |
| Full FRR syntax pass, cuối /72 | 38 | 39 | 39 |
| Số lần gọi model | 72 | 369 | 370 |
| Số sửa trung bình / lượt | 0 | 4,125 | 4,139 |
| Số sửa trung bình / lượt pass | 0 | 0 | 0 |
| Fail lần đầu | 61 | 60 | 60 |
| Fail lần đầu → pass cuối | Không sửa | 0/60 | 0/60 |
| Pass ở mốc sửa 1 / 3 / 5 | 11 / 11 / 11 | 12 / 12 / 12 | 12 / 12 / 12 |

Full syntax yêu cầu cả parser và daemon load, không chỉ JSON hợp lệ.
Mốc của B1 là trạng thái một lần sinh được giữ nguyên, không phải B1 có sửa.
Số 0/60 giữ cả trajectory kết thúc environment_error, không giả chúng đã sửa
hết budget. Tổng 595 lần sửa, không đem lại thêm intent pass trong quỹ đạo.

## So sánh ghép cặp và bất định

Bootstrap 10.000 mẫu, seed 539, percentile CI 95%; lấy mẫu lại **ca trong từng
nhóm tác vụ**, giữ nguyên ba repeat và cả ba phương pháp của mỗi ca. Đơn vị
độc lập là 24 ca, không coi 72 repeat là 72 bài toán độc lập. Error vẫn ở cụm
lấy mẫu, không pass, và được thống kê riêng.

| So sánh | Chênh lệch pass (điểm %) | CI 95% (điểm %) | Ca tốt hơn / ngang / kém |
| --- | ---: | --- | --- |
| A1 − B1 | +1,39 | [0,00; 4,17] | 1 / 23 / 0 |
| A2 − B1 | +1,39 | [0,00; 4,17] | 1 / 23 / 0 |
| A2 − A1 | 0,00 | [0,00; 0,00] | 0 / 24 / 0 |

Khác biệt pass chỉ nằm ở `evaluation_ospf_01`: B1 2/3, A1 3/3, A2 3/3,
đều đạt ngay r0. Trong nhóm OSPF, delta agent−B1 +5,56 điểm %, CI [0;16,67];
các nhóm khác delta 0, CI [0;0]. Toàn bộ CI theo nhóm nằm trong summary JSON.
CI chứa 0 chưa cho thấy cải thiện rõ; CI suy biến [0;0] phản ánh dữ liệu quan sát
với nhiều kết quả giống nhau, **không chứng minh hai thuật toán tương đương**.
Không quy khác biệt r0 cho temperature, ngôn ngữ hay một nguyên nhân ngẫu nhiên
cụ thể khi chưa có thí nghiệm tách yếu tố.

## Chi phí thực đo

| Chỉ số | B1 | A1 | A2 |
| --- | ---: | ---: | ---: |
| Input tokens tổng | 94.098 | 723.834 | 956.137 |
| Output tokens tổng | 55.567 | 279.630 | 270.180 |
| LLM giây tổng | 2.813,80 | 16.414,96 | 19.905,49 |
| Verifier giây tổng | 921,90 | 4.175,06 | 4.365,12 |
| Trial wall giây trung bình | 52,23 | 286,87 | 338,87 |

A1 tốn khoảng 5,49 lần thời gian mỗi trial so với B1; A2 khoảng 6,49 lần.
Đây là tổng/trung bình các trial hoàn tất, gồm phần được giữ qua recovery;
không phải thời lượng một phiên Terminal, không bao gồm thời gian mất điện,
chờ sudo hoặc công việc ngoài trial. Tổng record cumulative có overhead nên
không buộc bằng LLM+verifier. Các trường nêu trên đều có giá trị thực đo.

## Phân loại nguyên nhân cuối

Mỗi lượt chỉ gán một tầng chặn cuối để không đếm trùng. Một lượt qua tầng này
có thể còn lỗi ở tầng sau chưa được quan sát; bảng không khẳng định đây là
toàn bộ lỗi tiềm ẩn trong cấu hình.

| Nhóm | Pass | FRR syntax/load fail | Output policy/contract fail | Định tuyến/đường đi fail | Environment error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Static | 9 | 0 | 0 | 43 | 2 |
| OSPF | 8 | 26 | 20 | 0 | 0 |
| eBGP/prefix | 0 | 50 | 4 | 0 | 0 |
| Path/regression | 18 | 0 | 0 | 35 | 1 |
| Tổng | 35 | 76 | 24 | 78 | 3 |

### FRR syntax và daemon load: nút thắt của OSPF/eBGP

OSPF có 26 terminal fail ở `vtysh_parser`. Ví dụ OSPF01 B1 repeat0 r0 sinh
`network 10.0.12.0 0.0.0.255 area 0`, FRR 10.7.1 trả `% Unknown command`.
Model dùng dạng wildcard thay vì dạng được parser FRR của lab chấp nhận.

eBGP có 17 terminal parser fail và 33 terminal daemon-load fail. Ví dụ
BGP01 B1 repeat0 r0 sinh `no bgp ebgp-retransmit` và
`neighbor ... ebgp-multipath`, bị parser từ chối. BGP01 A1 repeat0 r5 qua
parser nhưng daemon trả `% Can not configure the local system as neighbor`:
đây là lỗi peer/local IP, không thể gọi parser pass là full syntax pass.

Evidence: các `round-*/record.json` và `evaluation/syntax/*-command.json`
trong `evaluation_ospf_01-B1-0`, `evaluation_ebgp_prefix_01-B1-0`,
`evaluation_ebgp_prefix_01-A1-0` của run cuối.
**54/54 BGP chưa tới kiểm chứng định tuyến cuối**, nên chưa thể kết luận model
thất bại chủ yếu ở suy luận prefix policy; nó đang bị chặn sớm hơn.

### Output policy: không đồng nghĩa JSON hỏng

24 terminal lỗi `output_parser/model_output` thực tế đều do execution policy:
20 OSPF bị chặn token đầu dòng `area`, 4 BGP bị chặn `border-gateway`.
Ví dụ OSPF02 A2 repeat0 r5 trả JSON đọc được, nhưng config có
`area 0.0.0.0` và các `network` thiếu phần area. Whitelist trong
`src/a1_intent_routing/one_pass.py:parse_configs` chặn trước khi FRR kiểm tra.

Chưa có bằng chứng chỉ mở whitelist sẽ làm 24 lượt này pass; cấu hình vẫn
có thể sai cú pháp/ngữ nghĩa. Cần audit policy bằng probe hợp lệ và không hợp
lệ trên dev, không tự đổi nhãn “policy fail” thành “evaluator lỗi” hoặc pass.

### Static/path: cấu hình nạp được nhưng chuyển tiếp sai

78 terminal fail cùng có lab fail và Batfish fail ở cấp tool. Các bằng chứng
gồm không có route, probe không tới đích, hoặc path khác chuỗi yêu cầu.
Không chỉ dựa vào ping để kết luận sai/đúng đường đi.

Ví dụ Static02 A2 repeat0 r5: R1 sinh
`ip route 192.168.2.0/24 10.0.23.1 1`, trong khi R1 không nối trực tiếp subnet
10.0.23.0/30; cùng record Batfish cho chiều liên quan có `NO_ROUTE`, lab không
nhận probe. Chiều khác có thể tới đích nhưng vẫn đi sai chuỗi. Evidence được
giữ tại `runs/evaluation-official-vietnamese-independent-02/evaluation_static_02-A2-0/round-5/`.

Trong 113 terminal lượt có đủ Batfish và lab report, 35 cùng pass và 78 cùng
fail. Không thấy bất đồng **trạng thái toàn tool ở vòng cuối**; điều đó không
thay cho audit từng property hoặc mọi vòng lịch sử. Không xóa disagreement
được lưu ở những artifact khác.

### Vòng sửa chưa thoát lỗi lặp

A1 có 45 trajectory và A2 có 23 trajectory mà nội dung raw assistant output
của tất cả vòng sửa r1 trở đi giống hệt nhau. Đây là so sánh chuỗi output,
không chuẩn hóa tương đương cấu hình, và không yêu cầu r0 giống r1.
A1 có 297 repair request, message cuối literal `FAIL`; các repair A2 có
message structured `status/errors`. Không thấy thiếu feedback hoàn toàn,
nhưng chưa chứng minh mỗi feedback đều đầy đủ/tối ưu bằng audit sâu từng field.

811/811 record có context thực 8192 và preflight hợp lệ; 0 response dừng do
`done_reason=length`. Không có bằng chứng cap 2048/context 8192 là nút thắt
trong campaign này. Không kết luận tăng cap, tăng temperature hoặc thêm vòng
sửa sẽ tăng pass. Không kết luận Qwen 4B nói chung không thể làm tác vụ này.

### Ba environment_error: route host thay đổi khi reset

| Ca / method / repeat | Vòng cuối | Quan sát trước → sau |
| --- | ---: | --- |
| static_04 / A2 / 0 | r4 | Default route Wi-Fi metric 600 → 20600 |
| static_06 / A2 / 0 | r4 | Route Wi-Fi có thêm flag `linkdown` |
| path_regression_03 / A1 / 1 | r2 | Route Wi-Fi có thêm flag `linkdown` |

Trong cả ba `evaluation/reset/reset-isolation.json`, container IDs lab đã đổi,
source files không đổi, other containers và network IDs không đổi; so sánh
route host làm `other_resources_unchanged=false`. Guard vì thế chặn trước
intent verification. Snapshot không chứng minh tiến trình nào gây thay đổi
Wi-Fi; không quy việc thay route host cho runner hoặc model khi chưa có log
nhân quả. Giữ environment_error là đúng với evidence hiện có.

## Hướng khắc phục theo ưu tiên

| Ưu tiên | Công việc trên dev | Điều kiện đánh giá hiệu quả |
| --- | --- | --- |
| 1 | Tái hiện lỗi FRR bằng probe trung tính; xác minh grammar OSPF và BGP, mapping local/peer IP; đối chiếu policy whitelist | Đo riêng JSON, policy, parser và daemon-load pass; không lấy schema/parser pass làm intent pass |
| 2 | Thiết kế hướng dẫn FRR ngắn và biểu diễn endpoint rõ ràng từ topology công khai; thử cặp control/treatment trên cùng dev | Prompt chung không chứa lời giải/reference; B1/A1/A2 cùng initial input/settings; full syntax và intent tốt hơn |
| 3 | Audit A2: feedback chỉ rõ router, command lỗi, route/trace quan sát được, kỳ vọng; kiểm việc chọn/cắt feedback | Đúng lỗi thực, không rò reference/route đáp án; giữ A1 literal PASS/FAIL để không nhập nhằng ablation |
| 4 | Với static/path, thử cách biểu diễn trực tiếp link/interface/peer để giảm nhầm next hop và yêu cầu bảo toàn kết nối nền | Lab+Batfish đạt cả reachability/path/regression, không chỉ sửa một chiều |
| 5 | Điều tra reset guard và nguồn biến động Wi-Fi; phân biệt tài nguyên lab với biến động môi trường ngoài | Probe cô lập xác nhận guard vẫn phát hiện thay đổi host do runner; không bỏ check route hoặc tự đổi error thành pass |
| 6 | Sau khi lỗi hệ thống được loại trừ, khảo sát model 6–8B nếu tài nguyên thực cho phép | So sánh trên dev cùng thiết lập công bằng, báo cáo full syntax/intent/token/time; không mặc định model lớn thắng |

Các pilot dev trước đây đã thử cap 2048/3072 và prompt hướng dẫn eBGP v2 mà
chưa cải thiện full syntax/intent; xem
[output budget](dev-qwen-output-budget-pilot.md),
[FRR syntax prompt](dev-qwen-frr-syntax-pilot.md),
[topology representation](dev-topology-representation-pilot.md).
Không đề xuất lặp lại nguyên các treatment đó như một giải pháp đã có hiệu quả.
Cần giả thuyết mới, đối chứng và tiêu chí đo cụ thể trên dev.

Giữ nguyên campaign này làm kết quả phiên bản đã freeze. Phân tích eval chỉ
dùng mô tả lỗi/giới hạn; không dùng các địa chỉ, lời giải hoặc lỗi riêng của eval
để tối ưu prompt. Nếu thay prompt/model/settings/evaluator: version và hash mới,
ghi rõ loại thay đổi, phát triển trên 8 dev. Do eval đã được xem, lần chạy lại
trên cùng 24 ca phải công bố là đánh giá lại trên tập đã biết; một kiểm định độc
lập mới cần holdout chưa dùng phát triển. Không chọn best-of giữa các campaign.
Replay candidate để audit evaluator là kết quả audit riêng, không thay thế
kết quả model nguyên thủy. B0 phải tiếp tục là SyNET gốc trong bảng structured.

## Trạng thái sau báo cáo

Đã tạo thống kê, CSV từng trial, CI theo ca và truy nguyên tầng lỗi từ artifact.
Đã kiểm đủ identities, summaries trùng kết quả cuối, restore evidence pass,
và các report bắt buộc của 35 terminal pass. Đây là **phân tích offline trên
bằng chứng lab thật đã lưu**, không phải một lượt lab/model mới hoặc unit test
chứng minh hệ thống vừa được sửa. Chưa thay prompt, oracle, evaluator/settings,
chưa chạy lại evaluation và chưa commit/push.

Bước tiếp theo là audit và thí nghiệm dev có đối chứng theo các ưu tiên trên.
Kết quả đủ để báo cáo trung thực giới hạn hiện tại; chưa đủ để tuyên bố agent
đạt mục tiêu nâng success rate hoặc hệ thống sẵn sàng hiểu intent tự do ổn định.
