> Cập nhật nguồn nghiệm thu 2026-11-14: đã đọc đủ3trang `Group12_Proposal.pdf` đã nộp. Bốn nhánh gồm SyNET; Việt–Anh dev bắt buộc;6–8B mở rộng. Phần chọn DOCX/ước lượng67% bên dưới là lịch sử, đã được [bảng nghiệm thu](../acceptance/README.md) thay thế. Không thay provenance số liệu gốc.

# Đánh giá tiến độ A1 và kế hoạch hoàn thành — 2026-11-14

## Kết luận

Ước lượng **67% khối lượng/readiness, khoảng65–70%**, chưa sẵn sàng nộp cuối kỳ.
Đây là đánh giá quản lý công việc theo bằng chứng, không phải điểm môn hoặc tỉ lệ
intent pass. Không lấy112unit tests,216lượt đã chạy hay số dòng code làm100%đồ án.

Đã có hệ thống thật, benchmark và lượng evidence đáng kể. Phần còn thiếu là
khả năng tự sửa đạt toàn ca, độ đúng BGP/prefix và coverage verifier, khảo sát
đã hứa, phân tích đủ metric, sản phẩm nộp và nghiệm thu tái lập/demo.
Pass ít không đồng nghĩa tự động trượt đồ án: proposal nói rõ không mặc định
agent tốt hơn baseline. Tuy nhiên kết quả âm không thay cho những công việc
chưa làm hoặc khả năng tự sửa chưa chứng minh.

[Bảng trạng thái máy đọc được](../../results/project-status-20261114.json).

## Nguồn phải phân biệt

Đã đọc trực tiếp PDF:
`/home/xuandong/4_Ai_UngDung/Doan/docs/NT539.R11_DeTai_CuoiKy.pdf`,
SHA256 `518fac5a9aac95f0be10535635061086dbf41fa94e204074f326160fdf8b87bf`.
A1 yêu cầu natural intent → sinh–kiểm chứng–sửa; baseline LLM one-pass;
metric intent success, syntax validity, repairs, token/time. Sản phẩm cuối:
code/README, báo cáo6–10trang, slide và video/demo. Rubric15/25/30/15/15%
lần lượt cho bài toán, hệ thống, evaluation, giới hạn/rủi ro, trình bày/phản biện.
Trọng số rubric đó khác bảng tiến độ bên dưới; không suy67%hoàn thành =6,7điểm.

**File người dùng chỉ định lần này:**
`/home/xuandong/4_Ai_UngDung/Doan/docs/ Group12_Proposal_SyNET_Baseline.docx.docx`,
SHA256 `5dc6d5b0f7656813403c46b5bdc11931238440dabe1f147f0f33ef07bb462495`.
Tên có dấu cách đầu và hai đuôi docx, nhưng nội dung có **ba nhánh Qwen**,
không có baseline SyNET. Nội dung yêu cầu khảo sát model6–8B và vài cặp
intent Việt–Anh trên dev; đánh giá đầy đủ model thứ hai mới là mở rộng.

Bản khác `Group12_Proposal_SyNET_Baseline.docx`, SHA256
`f6930b73d8eca88c93e89cbd4836fa40c852d08be1966ff0f83c19e75f262baf`,
đã dùng trước đây, có bốn nhánh B0/B1/A1/A2, hai input mode và coverage có điều
kiện cho SyNET; model6–8B được ghi là mở rộng. Không được nhầm tên file với nội
dung hoặc lấy điều kiện dễ hơn từ bản khác để bỏ cam kết.

Bảng67% dùng đúng file người dùng vừa chỉ định. B0/structured từng được giao
riêng vẫn theo dõi như cam kết trước, **không tự xóa khỏi scope/code/results**.
Không đổi nguồn của các campaign cũ hoặc ghi đè `results/proposal-source.json`.
Chốt danh sách nộp theo bản Thầy thực sự duyệt trước nghiệm thu cuối.

## Cách tính và trạng thái

Điểm dưới đây là credit khối lượng có bằng chứng, do người đánh giá chọn trọng
số, không do Thầy quy định. Partial vừa phản ánh phần đã làm, vừa giữ việc chưa
nghiệm thu. Sai số đánh giá khoảng vài điểm phần trăm là bình thường.

| Nhóm việc | Trọng số | Đã ghi nhận | Trạng thái và lý do |
| --- | ---: | ---: | --- |
| Nguồn/yêu cầu/phạm vi | 5 | 5 | Đã đối chiếu PDF/DOCX, IPv4/routing, tách oracle/public input |
| Benchmark32ca | 10 | 10 | Đủ8dev/24eval, cân bằng4nhóm, base/reference/oracle riêng, controls thật |
| Hai lab và ba tool | 15 | 13 | Đã chạy thật; còn gap mô hình BGP và giới hạn multipath/coverage |
| One-pass + A1/A2 | 15 | 12 | Có independent trajectories, feedback/budget/log thật; thiếu full fail→pass proof |
| Độ đúng4nhóm tác vụ | 15 | 8 | Static/path có pass, OSPF mới có full lab pass; LLM BGP chưa có full pass |
| Chạy evaluation | 10 | 9 | Vietnamese216/216, structured288/288; còn env/coverage và chưa có recipe cải tiến đã freeze |
| Metric/thống kê | 10 | 7 | Có token/time/syntax/repairs/CI; chưa đóng toàn bộ regression/breakage/milestone-cost/report |
| Việt–Anh và khảo sát6–8B | 5 | 0 | Chưa tìm thấy evidence thực hiện; structured không phải intent tiếng Anh |
| Đóng gói/tái lập | 5 | 3 | Có README/pins/scripts; chưa nghiệm thu fresh package không lệ thuộc file tạm |
| Báo cáo/slide/video-demo | 10 | 0 | Chưa thấy bộ nộp cuối hoàn chỉnh trong repo/thư mục nguồn được chỉ định |
| **Tổng** | **100** | **67** | **Khoảng65–70%, chưa phải ready-to-submit** |

Không có artifact trong các vị trí đã kiểm không chứng minh nhóm chưa từng
làm ở nơi khác; các mục thiếu ở đây là **chưa có bằng chứng để nghiệm thu**.
Các báo cáo kỹ thuật trong docs/phases là nguồn viết bài cuối, chưa tự động là
báo cáo6–10trang/slide/video đúng định dạng nộp.

## Đã hoàn thành có bằng chứng

- Đúng hướng A1: intent tiếng Việt + topology/base → full configs → checker →
  lab/Batfish → feedback. Baseline sinh một lần, không nhận lỗi để sửa; việc
  evaluator chấm baseline không biến nó thành agent.
-32ca theo split đã hứa; source benchmark/public/oracle/reference riêng.
- Hai topology3/6router chạy tuần tự; không chỉ schema/mocks. Reference/fault
  dev mới8/8đạt; controls evaluation24ca có evidence độc lập trong campaign.
- FRR parser + daemon load; policy/complete-router gate; clean reset, timeout,
  packet path evidence; phân biệt ping round-trip với directed delivery.
- Logging candidate thất bại, request/response/hash, token API thật,
  LLM/tool/total time, repair_index, milestones, status và disagreements.
-112unit/contract tests đạt trong lần sửa code gần nhất. Đây là lớp kiểm tra
  khác với probe FRR và evidence lab thật, không cộng chung thành pass routing.
- Vietnamese đã chạy đủ216unique trials; full saved-candidate dev replay đủ
  26/26, restore cuối pass15:06:51 UTC+07. Đây là thời điểm quan sát, không là
  xác nhận máy/lab luôn sẵn sàng sau đó.

## Đã triển khai nhưng chưa đạt chất lượng/nghiệm thu

### Hiệu quả sinh và tự sửa

| Vietnamese primary | Pass | Fail | Environment error | Lượt |
| --- | ---: | ---: | ---: | ---: |
| B1 | 11 | 61 | 0 | 72 |
| A1 | 12 | 59 | 1 | 72 |
| A2 | 12 | 58 | 2 | 72 |

Không có fail→pass trong hai quỹ đạo agent của campaign này; tất cả pass đã
đạt r0. A1/A2 tốn thời gian trung bình khoảng5,49×/6,49×B1. Chênh lệch agent−B1
1,39điểm%, CI95%[0;4,17], chưa chứng minh lợi ích sửa. Không gọi baseline thấp
hoặc agent không thắng là vi phạm một lời hứa thắng baseline vốn không có;
nhưng cần demo tự sửa end-to-end thực sự để nghiệm thu chức năng A1.

Lượt dev cải tiến đã tăng syntax và OSPF, chưa cải thiện tổng thể: v1/v4 cap2048
cùng3/8ca cuối đạt, với regression static/path. Full replay26config:
6pass/18fail/2environment_error; đây là outputs/rounds tương quan từ dev,
**không so tỷ lệ6/26 với35/216để kết luận model tốt hơn**.

### eBGP/prefix và verifier

Reference BGP đúng có thể chạy, nên không phải toàn bộ lab BGP chưa triển khai.
LLM chưa sinh được BGP full pass trong các diagnostic gần nhất:
BGP01 thiếu policy,14Established nhưng14Policy/0prefix nhận, labfail/BFpass;
BGP02 có4Active/10Established, thiếu prefix/peering và bất đồng5property dù
hai report cùngfail. BGP01 có17property bất đồng. Giữ cả hai environment_error.

Output/context cũng đã có bằng chứng: v4 policy tường minh bị cắt cap2048;
cap3072 tạo được JSON nhưng sửa cần8333token vượt8192; context12288 đã được
API xác nhận và cho chạy diagnostic. Tăng cap/context giải quyết được giới hạn
payload, **không tự giải quyết semantics BGP**. Không nâng mặc định toàn bộ
pipeline chỉ vì một candidate qua syntax/Batfish.

### Phân tích còn thiếu

Đã có metric bắt buộc ở raw và các bảng chính, CI bootstrap10.000mẫu theo ca.
Chưa có bộ tổng hợp cuối thống nhất đầy đủ regression success/breakage với
mẫu số, chi phí tích lũy theo mốc1/3/5, và mọi input mode/coverage/uncertainty.
Ví dụ terminal raw Vietnamese có80check regression.reachability và80path
pass; đây là check instances, không phải80ca, và chưa là tỷ lệ toàn benchmark.
Phải báo cả check chưa tới vì gate/env, không suy100%regression trên mọi trial.

Structured288lượt có85environment_error và36B0unsupported theo primary.
76error là Batfish service loss đã có audit/recovery evidence; primary giữ
nguyên. Cần hoàn tất cách công bố recovery/sensitivity/coverage, không đổi
nhãn raw cũ hoặc dùng agent trajectory bị dừng như đủ5repair.

## Những cam kết chưa có evidence nghiệm thu

1. **Khảo sát model6–8B trên máy thật.** Bản người dùng chỉ định yêu cầu khảo
   sát, dù full evaluation model thứ hai là mở rộng. Inventory Ollama lúc
   15:56:27ngày14/11chỉ có Qwen4B; chưa tìm thấy run survey6–8B trong docs/results.
   Cần đo load/context/RAM/VRAM/time và kết quả trên dev. Không được tuyên bố
   bất khả thi chỉ từ VRAM4GB; cần thử cơ chế GPU/CPU phù hợp và ghi giới hạn thật.
2. **Vài cặp intent Việt–Anh tương đương trên dev.** System prompt tiếng Anh
   không phải English-intent experiment; structured mode cũng không thay nó.
3. **Một demo fail→repair→full pass có evidence.** JSON/syntax/Batfish-only
   repair không đủ. Model phải sửa từ candidate lỗi, không được chèn reference.
4. **Sản phẩm nộp:** báo cáo6–10trang, slides, video/demo, bản code/README
   đóng gói có thể tái lập từ nguồn sạch.

### SyNET: sổ cam kết riêng, không âm thầm bỏ

Đã tái sử dụng SyNET gốc, commit/dependencies/patches/adapter; không phải
template solver giả. Structured primary B0 có72lượt:18pass/36unsupported/
18environment_error. Coverage đã khóa12/24ca static/path; OSPF/eBGP ngoài
adapter hiện có. Bản proposal bốn nhánh cho phép công bố coverage subset có điều
kiện, không tự hứa adapter phủ24/24. Không đánh đồng unsupported với fail LLM.

Nếu bản bốn nhánh là bản Thầy duyệt hoặc giữ cam kết trước của người dùng,
phải hoàn tất B0 so sánh trên tập chung đã khóa, môi trường/coverage/timing và
bảng paired results; không tự thay bằng solver khác. Không yêu cầu viết lại
SyNET hỗ trợ mọi FRR policy nếu văn bản không hứa điều đó, và không coi baseline
ngoài đã xong chỉ nhờ tên thư mục hoặc solver exit0.

## Kế hoạch hoàn thành theo phụ thuộc và điều kiện kết thúc

Không đặt timebox theo ngày/buổi; chỉ giữ timeout kỹ thuật và điều kiện nghiệm
thu. Ưu tiên cam kết bắt buộc trước phần nâng cấp. Không đặt mục tiêu giả
100%intent pass hoặc hứa điểm số; mục tiêu là đủ chức năng/phạm vi, bằng chứng
và sản phẩm. Các kết quả âm được công bố, các mục chưa làm không tự chuyển done.

| Giai đoạn | Việc phải làm | Điều kiện nghiệm thu |
| --- | --- | --- |
| P0: khóa sổ cam kết | Gắn từng requirement vào đúng PDF/proposal/yêu cầu trước; tách3Qwen với B0/structured | Có checklist nguồn, artifact và tiêu chí done; không bỏ mục chỉ vì khó |
| P1: đóng BGP/verifier | Calibration độc lập peering, default policy, import/export, prefix allow/deny, propagation; đối chiếu pinned FRR/Batfish; version mọi adapter/grader change | Positive reference đạt; negative controls bị bắt đúng; coverage/default semantics rõ; không ignore warning/xóa bất đồng để cứu pass |
| P2: hoàn tất survey đã hứa | Khảo sát ít nhất một model6–8B phù hợp máy;4cặp VI–EN dev tương đương (mỗi nhóm1cặp), control/input/settings công bằng | Có model/tokenizer/settings/resource hashes, measurements và kết quả thật; không dùng eval chọn model/prompt |
| P3: dev full trajectories | Prompt/hints theo protocol từ public facts, chung giữa B1/A1/A2 cho cùng ca; giữ baseline một lần; dùng8dev, đủ budget/milestone; thử self-repair có nguồn lỗi thật | Các nhóm tác vụ có ví dụ LLM full pass; ít nhất một repair full pass minh họa A1; regression/fail/env giữ đúng; không dùng reference làm output |
| P4: freeze và đánh giá | Chọn recipe trên dev; fresh readiness cho version mới; giữ primary cũ. Báo rõ re-evaluation trên24eval đã xem; thêm holdout mới nếu cần bằng chứng độc lập | Đủ24×3method×3repeat, cùng initial settings/oracle; nếu B0 vẫn giữ thì structured/common subset đúng coverage đã khóa; không chọn best-of giữa versions |
| P5: chốt toàn bộ số liệu | Syntax đầu/cuối, intent/regression/breakage, repairs, token/time, mốc1/3/5; paired bootstrap theo ca/nhóm10000mẫu | Bảng/biểu đồ có mẫu số, CI và error counts; cả ba repeat/phương pháp cùng ca trong cụm; scoreable sensitivity không thay primary |
| P6: sản phẩm nộp | Viết6–10trang từ evidence, slide, CLI demo/video các protocol và repair/regression, README/pinned setup, package/manifest sạch | Chạy lại từ package mới; không phụ thuộc file tạm thiếu trong repo; không đưa secrets/models/raw runs/references vào Git; nhóm giải thích được mọi giới hạn |

P1/P2 là đường găng kỹ thuật; khung báo cáo và inventory evidence có thể chuẩn
bị cùng lúc. P4 chỉ mở sau P1–P3đủ evidence, không chạy eval liên tục để chọn
prompt. Không tăng sửa quá5, không nới oracle để đạt tỷ lệ đẹp.

Hai đầu vào Vietnam/structured không thay cho VI/EN. Khảo sát6–8B không đồng
nghĩa phải đánh giá đầy đủ model thứ hai. UI, fine-tuning, database hay framework
mới không phải điều kiện nghiệm thu A1 trong nguồn đã đọc.

## Rủi ro phải công bố và kiểm soát

- Model4B có giới hạn suy luận topology/policy; đầu ra đẹp/cú pháp đúng vẫn sai.
  Survey model lớn hơn chỉ là giả thuyết cần đo, không bảo đảm thắng.
- Batfish Cumulus/FRR subset không mặc nhiên mô hình đủ default semantics của
  FRR10.7.1. Mọi semantic adapter cần neutral controls/lab thật và freeze mới;
  không sửa candidate model để grader thấy một cấu hình khác.
- Eval đã được phân tích. Tối ưu chỉ trên dev; lần chạy lại cùng24ca phải
  công bố là tập đã biết. Holdout bổ sung không thay/xóa kết quả32ca gốc.
- Tài nguyên GPU/CPU và sudo là điều kiện vận hành thật, không là lý do bỏ khảo
  sát hoặc tính thiếu evidence thành pass. Ghi blocker cụ thể, tiếp tục offline.
- Điểm môn và đánh giá của Thầy không thể suy từ67%trên checklist. Không có
  cơ sở hứa được cộng bao nhiêu điểm hoặc không bị trừ khi còn hạng mục thiếu.

Lượt audit này chỉ đọc nguồn/kết quả và tạo tài liệu kế hoạch; không gọi model,
chạy lab, tải dependency/model hoặc thay dữ liệu/kết quả đã freeze.
