# Nghiệm thu đồ án A1

Bảng dưới đối chiếu từng yêu cầu của đề A1 và proposal đã nộp với bằng chứng trong repo, cập nhật
22/12/2026. Nguồn cam kết là bản PDF proposal đã nộp (`Group12_Proposal.pdf`, SHA256 `28cb9b5b…73a4`)
và đề cuối kỳ (`NT539.R11_DeTai_CuoiKy.pdf`, SHA256 `518fac5a…87bf`); hai tệp này nằm ngoài Git.

Quy ước trạng thái: **Đạt** là có bằng chứng đúng phạm vi; **Một phần** là đã triển khai nhưng còn
điều kiện; **Mở rộng** là không bắt buộc. Lượt công cụ pass, fixture pass và intent pass đủ ba công cụ
là ba đơn vị khác nhau.

| Yêu cầu | Bằng chứng | Trạng thái | Còn thiếu |
|---|---|---|---|
| Intent → sinh → kiểm chứng → tự sửa | Runner fresh-choice (`ops/`), trajectory lưu trong `runs/`; ví dụ sửa thành công ở báo cáo mục 6.2 | Đạt | – |
| B1 sinh một lần, cùng input/model/tham số với A1, A2 | Manifest khóa hash của từng hàng chạy | Đạt | – |
| 32 ca: 8 dev + 24 đánh giá, 4 nhóm cân bằng | `data/benchmark/manifest.json`, `scripts/validate_benchmark.py` | Đạt | – |
| Phạm vi IPv4 static, OSPF, eBGP/prefix, đường đi, hồi quy | Benchmark và hai topology; kiểm soát 24/24 tham chiếu pass, 48/48 lỗi gieo bị bắt | Một phần | eBGP chưa chạy trên tập đánh giá với 14B |
| Ba công cụ thật, kiểm cú pháp trước khi nạp lab | `syntax_checker`, `batfish_verifier`, `lab_ping_tester` | Đạt | Một số ngữ nghĩa BGP ngoài phạm vi mô hình Batfish được ghi là coverage gap |
| 1 lần sinh đầu + tối đa 5 lần sửa, hai quỹ đạo riêng | Runner và chỉ số số vòng sửa (`results/*-metrics-*.json`) | Đạt | – |
| B0 SyNET gốc, không thay bằng solver tự viết | `docs/B0_COVERAGE.md`, `docs/reproducibility/synet.md` | Đạt trong phạm vi hỗ trợ | Không phủ OSPF, eBGP (12/24 ca) |
| Hai chế độ đầu vào: có cấu trúc và tiếng Việt | Kết quả primary structured và tiếng Việt (`results/official-*`) | Đạt | – |
| Khảo sát Việt–Anh trên dev | `scripts/survey_languages.py`, 4 cặp | Đạt khảo sát | Mẫu quá nhỏ để kết luận tương đương |
| Model 6–8B (mở rộng) | Qwen2.5-7B trên dev; thêm Qwen2.5-14B | Mở rộng | 14B nằm ngoài khoảng model của proposal |
| Oracle và tham chiếu không lọt vào payload model | Unit test payload, request thô | Đạt | – |
| Giữ fail, environment error, bất đồng Batfish/lab | Trạng thái E công bố riêng ở mọi bảng | Đạt | – |
| Chỉ số: cú pháp, thỏa mãn intent, số vòng sửa, token, thời gian | `scripts/metrics_fresh_choice.py` | Đạt | – |
| Thống kê ghép cặp theo ca, bootstrap CI 95% 10.000 mẫu, sign test | `scripts/analyze_fresh_choice.py`, `scripts/compare_holdout_p2_p1.py` | Đạt | – |
| Khóa phiên bản trước đánh giá; không chỉnh theo tập đánh giá | `docs/GIAO_THUC_DANH_GIA*.md`, `docs/GIAO_THUC_PHU_LUC_1*.md`, các tệp `.lock.json` | Đạt | Hậu kiểm P2 trên 24 ca đánh giá chưa chạy |
| Mã nguồn và README tái lập | README, `docs/environment.md`, `docs/reproducibility/` | Một phần | Chưa dựng lại toàn bộ trên máy mới |
| Báo cáo, slide, demo | `docs/bao-cao/BaoCao_A1_Nhom12.docx`, slide Canva, `scripts/demo_fresh_choice.py` | Một phần | Video hoặc demo trực tiếp |

Kết quả và hạn chế xem ở [README chính](../../README.md). Nhật ký nghiệm thu đầy đủ của giai đoạn
tháng 11/2026 (bảng cũ, sáu đầu việc, các đợt BGP) giữ nguyên tại
[nhat-ky-nghiem-thu-2026-11.md](nhat-ky-nghiem-thu-2026-11.md).
