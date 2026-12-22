# Project instructions

## Nguồn và mục tiêu

Dự án A1, NT539.R11, Nhóm 12: sinh cấu hình định tuyến FRR từ intent tiếng Việt,
kiểm chứng và tự sửa, so sánh định lượng với LLM one-pass.
Đọc `docs/source-review.md`, `references/assignment.txt`, `references/proposal.txt`
trước khi thiết kế. PDF/DOCX cùng tên là bản gốc để đối chiếu.
Đề cuối kỳ quyết định yêu cầu môn; proposal hiện tại quyết định cam kết của nhóm.
Slide và bài mẫu trong ZIP không tự bổ sung hoặc thay đổi phạm vi A1.
Khi có mâu thuẫn, ghi rõ bằng chứng thay vì âm thầm đổi yêu cầu.

## Cam kết phải giữ

- IPv4, static, OSPF, eBGP/prefix policy, path constraints, regression.
  VLAN và packet-filter ACL ngoài phạm vi; prefix filtering không là firewall.
- 32 ca: 8 dev + 24 eval, chia đều 4 nhóm tác vụ; dự kiến 2 dev + 6 eval/nhóm.
  Không sửa prompt dựa vào eval. Oracle và reference configs phải độc lập với
  cấu hình LLM; oracle/đáp án tham chiếu không được lọt vào payload gửi model.
- 3 phương pháp riêng: one-pass, pass/fail feedback, structured-error feedback.
  Dùng cùng input/model/generation settings và cùng oracle để chấm. Baseline chỉ
  sinh một lần; evaluation vẫn kiểm chứng cấu hình baseline nhưng không trả lỗi để sửa.
- Lần sinh đầu: repair_count=0. Tối đa 5 lần sửa sau đó, tức tối đa 6 lần sinh.
  Hai agent là hai quỹ đạo riêng; mốc 1/3/5 lấy trong từng quỹ đạo, không phải ba
  mẫu độc lập. Prompt/chính sách không được phụ thuộc tổng ngân sách.
- Mỗi ca/phương pháp 3 lượt, lab sạch; 3-router và 6-router chạy tuần tự.
  Model 4B lượng tử hóa là hướng pilot, 6–8B là khảo sát; chưa chốt model/tag/context.
- Ba tool dự kiến: syntax_checker, batfish_verifier, lab_ping_tester.
  Dữ liệu JSON đúng schema không chứng minh cấu hình FRR đúng cú pháp hay định tuyến đúng.
  Chỉ áp cấu hình đã qua kiểm tra cú pháp lên lab riêng, chờ hội tụ có timeout.
  Kiểm tra đường đi cần bằng chứng đường đi, không chỉ ping thành công.
- Trạng thái cuối pass/fail/environment_error; chỉ pass khi đủ kiểm tra bắt buộc
  có bằng chứng. Unimplemented, missing dependency, timeout/lỗi hạ tầng không được
  tính là pass. Tính năng tool không hỗ trợ phải ghi rõ coverage, không âm thầm bỏ check.
- Lưu cấu hình thất bại, bằng chứng theo vòng, lỗi có cấu trúc, token thực, thời gian
  LLM/tool/tổng. Trường chưa đo để null/unavailable, không giả token=0.
  Bất đồng Batfish/lab phải được giữ, không chọn bên có lợi.
- Thống kê ghép cặp theo ca, bootstrap CI 95% theo ca trong từng nhóm tác vụ,
  10.000 mẫu; giữ cả ba lượt và các phương pháp của cùng ca trong cụm lấy mẫu.
  Không coi 72 lượt là 72 bài toán độc lập; công bố mẫu số và environment errors.

## Quy tắc triển khai

- Tôn trọng phạm vi công việc người dùng giao. Python đơn giản, ít dependency; chưa cần UI,
  database, Kubernetes, multi-agent framework hay fine-tuning.
- Kiểm tra máy thật bằng lệnh đọc có timeout. Phần cứng trong proposal chỉ là
  khai báo; đối chiếu bằng chứng có ngày ghi nhận trong docs/environment.md.
  Quan sát quá khứ không xác nhận trạng thái môi trường hiện tại.
- Giới hạn của giai đoạn foundation đã hoàn thành: không cài công cụ/hệ thống,
  dùng sudo, thay Docker/NVIDIA driver/firewall/network namespace/route host,
  tải model/image lớn, gọi API trả phí hoặc chỉnh global Codex config; phạm vi
  chỉnh sửa khi đó chỉ trong repo. Đây là giới hạn của foundation, không áp dụng
  mặc định cho các giai đoạn sau. Giai đoạn sau thực hiện theo phạm vi người dùng
  giao và quyền thực thi hiện hành; chỉ dẫn foundation cũ không chặn công việc
  đã được người dùng giao.
- Bước cần quyền hoặc thiếu dependency: ghi blocker cụ thể, tiếp tục phần offline
  độc lập. Chỉ hỏi khi câu trả lời thực sự chặn công việc được giao.
- Không tự tạo commit/push. Khi hoàn thành phạm vi được giao, cập nhật README, tests phù hợp
  và docs/progress.md theo kết quả thực tế.
  Giữ các chỉnh sửa sẵn có của người dùng. Không reset/clean hoặc force push.
- Không đưa references, secrets, models, raw runs vào Git. Commit benchmark, oracle,
  reference configs và fixtures nhỏ. Results tổng hợp nhỏ có thể theo dõi trong Git.
- Phân biệt rõ unit/contract test, smoke test có fixture, và kiểm chứng lab thật.
  Không tuyên bố baseline/agent đã hoạt động nếu mới có schema/fixture.

## Quy ước tài liệu

- Dùng văn phong kỹ thuật, tổ chức theo chức năng/giai đoạn, trạng thái hiện tại
  và bước tiếp theo; không gắn kế hoạch với thời điểm sinh hoạt.
- Không đặt timebox hoặc quy định dừng theo thời điểm cho giai đoạn triển khai.
  Giữ timeout kỹ thuật của từng lệnh/tool và điều kiện kết thúc theo phạm vi.
- Giữ ngày ghi nhận, bằng chứng và kết quả thực tế; không suy trạng thái môi
  trường hiện tại từ quan sát quá khứ. Không sửa nội dung gốc trong references/.

## Thiết kế cập nhật theo đặc tả người dùng — 2026-11-10

- Bốn phương pháp: B0 SyNET gốc không LLM, B1 Qwen one-pass, A1 PASS/FAIL,
  A2 structured errors. B0 không được thay bằng template/reference solver tự viết.
- Proposal SyNET đúng đã tìm thấy trong thư mục docs cấp trên, được sao chép byte-exact
  vào references/Group12_Proposal_SyNET_Baseline.docx; hash/đối chiếu tại results/proposal-source.json.
- Structured synthesis và Vietnamese end-to-end là hai input mode riêng.
- Prompt giao việc local tại docs/prompts bị ignore đúng đường dẫn. Prompt thực
  nghiệm tại prompts/ phải version hóa và lưu hash; không ignore mọi prompts/.
- Benchmark đầy đủ ở data/benchmark; ba ca data/dev là compatibility pilot cũ.
  Chỉ VERIFIED phần có evidence tool thật; không chạy LLM evaluation khi chưa
  hoàn tất readiness. Xem docs/reproducibility/experiments.md.
