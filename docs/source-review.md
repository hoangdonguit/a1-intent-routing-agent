> Cập nhật nguồn nghiệm thu 2026-11-14: đã đọc đủ3trang `Group12_Proposal.pdf` đã nộp. Bốn nhánh gồm SyNET; Việt–Anh dev bắt buộc;6–8B mở rộng. Phần chọn DOCX/ước lượng67% bên dưới là lịch sử, đã được [bảng nghiệm thu](acceptance/README.md) thay thế. Không thay provenance số liệu gốc.

# Rà soát nguồn ngày 2026-11-10

## Đối chiếu theo file người dùng chỉ định — 2026-11-14

Đã đọc trực tiếp đề gốc `../docs/NT539.R11_DeTai_CuoiKy.pdf` ở thư mục docs cấp
trên (SHA256 `518fac5a9aac95f0be10535635061086dbf41fa94e204074f326160fdf8b87bf`)
và **` Group12_Proposal_SyNET_Baseline.docx.docx`**, SHA256
`5dc6d5b0f7656813403c46b5bdc11931238440dabe1f147f0f33ef07bb462495`.
Bản có dấu cách đầu/đuôi kép này có3nhánh Qwen, không có SyNET trong nội dung;
yêu cầu khảo sát6–8B và các cặp VI–EN dev. Bản đuôi đơn đã chọn ngày10/11có
4nhánh, structured/Vietnamese và coverage SyNET; hai nguồn không đồng nhất.

Audit tiến độ ngày14/11dùng đúng file người dùng mới nêu, không lấy tên file
để suy nội dung. Cam kết4nhánh từ yêu cầu trước vẫn giữ sổ riêng, chưa tự loại
B0; provenance của các run/bản nguồn cũ không đổi. Không ghi đè references hoặc
`results/proposal-source.json`. Chi tiết nguồn/trọng số/đầu việc:
[đánh giá và kế hoạch](phases/project-status-and-completion-plan-20261114.md),
[status JSON](../results/project-status-20261114.json).

Các mục bên dưới ghi lại lịch sử lựa chọn nguồn trước yêu cầu mới này.

## Nguồn chính đã đọc

1. `NT539.R11_DeTai_CuoiKy.pdf`: A1 là vòng sinh–kiểm chứng–sửa; baseline bắt buộc
   LLM sinh một lần. Chỉ số bắt buộc: intent success, syntax validity, số lần sửa,
   token và thời gian. Checkpoint buổi 9 cần prototype, tập kiểm thử và baseline.
   Rubric: bài toán 15%, hệ thống/agent 25%, evaluation 30%, giới hạn/rủi ro 15%,
   trình bày/phản biện 15%. Sản phẩm cuối gồm code/README, báo cáo 6–10 trang,
   slide và video/demo.
2. `Group12_Proposal.docx` đang có trong nguồn dự án, tiêu đề PROPOSAL A1,
   “Sinh cấu hình định tuyến từ intent có kiểm chứng tự động”. Đã đọc toàn bộ
   đoạn và bảng metric. Đây là bản dùng cho công việc này, không suy từ tên các
   phiên bản cũ trong lịch sử chat.
3. `Tài liệu học tập.zip`: đã kiểm kê 26 tệp nội dung, trích text PDF/PPTX,
   xem mục markdown notebook và rà nội dung liên quan tới môn hiện tại/A1.
   Đọc kỹ ba slide R11 trong thư mục Slide Thầy (Giới thiệu/Buổi1, Buổi2 ML,
   Buổi3 DL). Các bài lab mang mã O11 và đồ án SVM/DT/RF là tài liệu tham khảo
   ML, không phải đặc tả A1. Không kiểm toán từng dòng code của đồ án mẫu vì
   không dùng code đó cho dự án này.

## Điểm ảnh hưởng trực tiếp đến triển khai

- Đề lấy VLAN/ACL làm ví dụ. Proposal chủ động giới hạn định tuyến; giữ lời giải
  thích này, không tự thêm firewall/VLAN vào backlog bắt buộc.
- Ba phương pháp và cả topology 6 router/eBGP/prefix là cam kết cuối kỳ trong
  proposal hiện tại. Chỉ hoãn chúng khỏi giai đoạn foundation, không hạ thành tùy chọn.
- Model thứ hai đánh giá đầy đủ mới là mở rộng theo pilot. Chưa chọn tên model
  cụ thể chỉ từ mức 4B hoặc phần cứng được mô tả.
- Slide Buổi2 nhấn mạnh tách dữ liệu phát triển/đánh giá; dùng dev để chọn prompt,
  giữ eval riêng. Không cần huấn luyện RF/SVM hay neural network cho A1.
- Agent ở đây là vòng điều phối model và tool. Codex đang viết phần mềm;
  Codex không tự trở thành model thực nghiệm Ollama của dự án.
- Thiết kế chi tiết có thể chốt tại checkpoint; giai đoạn foundation ưu tiên giao diện dữ liệu,
  kiểm tra đầu vào và ba ca dev trước, tránh framework nặng.

## Đóng gói nguồn

`references/` có đề PDF + text, proposal DOCX + text, nguyên bản ba slide R11 +
text, danh mục ZIP và checksum SHA-256. Không chứa toàn bộ ZIP 76 MiB hoặc bài mẫu.
Thư mục này bị Git bỏ qua để không tự đưa tài liệu lớp học lên repository.
Khi cần tài liệu còn lại, người dùng có thể đặt ZIP gốc vào `references/`.

## Đối chiếu mở rộng — 2026-11-10

Tìm theo tên Proposal/SyNET trong references/ và /home/xuandong/Downloads không
thấy Group12_Proposal_SyNET_Baseline.docx. Chỉ có references/proposal.docx cũ.
Chưa đối chiếu được proposal mới. Thiết kế B0/B1/A1/A2, hai input mode và yêu cầu
SyNET ở giai đoạn hiện tại đến từ đặc tả trực tiếp của người dùng, không được
trình bày là nội dung trích proposal mới. Nguồn SyNET/Batfish và bằng chứng triển
khai nằm trong docs/reproducibility/.


### Tìm rộng và chọn đúng bản SyNET

Sau khi không thấy ở hai vị trí ưu tiên, đã tìm thấy hai file tên gần giống trong
`/home/xuandong/4_Ai_UngDung/Doan/docs/`. Bản có khoảng trắng đầu và đuôi `.docx.docx`
chỉ có ba nhánh Qwen, không chứa baseline SyNET. Bản `Group12_Proposal_SyNET_Baseline.docx`
đúng có bốn nhánh, structured/Vietnamese tách biệt và coverage SyNET; SHA-256
`f6930b73d8eca88c93e89cbd4836fa40c852d08be1966ff0f83c19e75f262baf`.
Đã so sánh cả Advanced.docx và Proposal.docx; không chọn theo tên/mtime.
Bản đúng được copy nguyên byte vào references/ (ignored), trích paragraph/table text
để đối chiếu. Nguồn chọn/hashes ở results/proposal-source.json.

Điểm cần kiểm lại trước đánh giá: context phải đủ và không cắt input âm thầm;
structured input không chứa route/cost lời giải; SyNET token not_applicable,
seed/timeout khóa và lặp chỉ đo ổn định/time. Pilot legacy đang chạy được giữ với
version của nó; không gọi đó là kết quả chính thức của phiên bản input/context
đã được sửa sau đối chiếu. OSPF cost do operator cố định từ intent gốc khác với
cost tham chiếu được thiết kế để thực hiện một đường đi; loại sau phải để riêng
trong reference design, không đưa cho model.
