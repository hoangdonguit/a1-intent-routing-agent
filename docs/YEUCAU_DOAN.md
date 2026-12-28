# Đối chiếu yêu cầu đồ án

Cập nhật 28/12/2026. Nguồn: đề cuối kỳ `NT539.R11_DeTai_CuoiKy.pdf` (SHA256 `518fac5a…87bf`) và proposal đã nộp
`Group12_Proposal.pdf` (SHA256 `28cb9b5b…73a4`), cả hai nằm ngoài Git. Khi các bản proposal khác nhau, PDF đã nộp quyết định.

| Yêu cầu | Bằng chứng | Trạng thái | Ghi chú |
|---|---|---|---|
| Intent → sinh FRR → kiểm chứng → tự sửa | `ops/`, `src/`; 21 lượt A2 pass nhờ sửa trên holdout | Đạt | |
| B1 sinh một lần, cùng input, model, tham số, bộ chấm | Manifest từng hàng chạy | Đạt | |
| B0 SyNET gốc, không tự viết solver thay | [B0_SYNET.md](B0_SYNET.md) | Một phần | Không hỗ trợ OSPF, eBGP (12/24 ca), vẫn tính trong mẫu số |
| A1 chỉ PASS/FAIL, A2 lỗi có cấu trúc, tối đa 5 lần sửa | `results/README.md` | Đạt | |
| 32 ca: 8 dev, 24 eval, 4 nhóm đều nhau | `data/benchmark/manifest.json` | Đạt | Thêm 24 ca `data/extension`, 17 ca `data/extension2` |
| IPv4 static, OSPF, eBGP và prefix, đường đi, hồi quy | Eval 14B đủ 4 nhóm | Đạt | eBGP dùng gợi ý L2 gần đáp án |
| Hai sơ đồ mạng: 3 router và 6 router đa AS | `topologies/` | Đạt | OSPF chỉ chấm được trên triangle3 |
| Ba công cụ thật, kiểm cú pháp trước khi lên lab | [KIEN_TRUC.md](KIEN_TRUC.md) | Đạt | |
| Đối chiếu Batfish với lab, giữ bất đồng | Trạng thái E | Đạt | |
| Oracle, tham chiếu không lọt vào payload | `tests/test_one_pass.py`, `tests/test_benchmark.py` | Đạt | |
| Hai chế độ đầu vào: JSON và câu tiếng Việt | `results/official-*` | Đạt | Câu tiếng Việt chỉ chạy với Qwen3-4B |
| Khảo sát cặp Việt–Anh trên dev | `results/acceptance-20261114/language-survey.json` | Đạt | 4 cặp, quá nhỏ để kết luận |
| Model 4B, context 4096 | [MOI_TRUONG.md](MOI_TRUONG.md) | Lệch, có công bố | Context thực tế 8192; 14B là phần mở rộng |
| Mỗi ca 3 lượt, lab sạch | `runs/`, tệp `*-metrics-*.json` | Đạt | |
| Chỉ số: intent, cú pháp, vòng sửa, token, thời gian | `results/*-metrics-*.json` | Đạt | |
| Ghép cặp theo ca, bootstrap 10.000 mẫu, CI 95% | `scripts/analyze_fresh_choice.py`, `compare_fresh_choice_arms.py` | Đạt | |
| Khóa phiên bản trước đánh giá | [giao-thuc/](giao-thuc/) | Đạt | |
| Mã nguồn và README chạy lại được | [huong-dan/tai-lap-thi-nghiem.md](huong-dan/tai-lap-thi-nghiem.md) | Một phần | Chưa dựng lại toàn bộ trên máy mới |
| Báo cáo 6–10 trang, slide, demo | `docs/bao-cao/`, `scripts/demo_fresh_choice.py` | Đạt, đã trình bày | Demo phát lại bằng chứng đã lưu, minh họa ở mục 4.5 của báo cáo |

Không kết luận "agent luôn tốt hơn": ở eBGP và với P1, A1 và A2 không hơn B1.
