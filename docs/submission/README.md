# Bộ nộp nháp giai đoạn tháng 11/2026

Thư mục giữ bản nháp báo cáo, slide và kịch bản demo của giai đoạn trước pipeline fresh-choice. Nội
dung và số liệu ở đây **không phải bản cuối**. Báo cáo cuối là `docs/bao-cao/BaoCao_A1_Nhom12.docx`;
kết quả cuối tóm tắt trong [README chính](../../README.md).

| Tệp | Nội dung |
|---|---|
| `report.md`, `report.pdf`, `report-v2.md` | Báo cáo nháp 8 trang |
| `slides.md`, `slides.pdf`, `slides-v2.md` | Slide nháp 10 trang |
| `demo.md`, `demo-v2.md` | Kịch bản demo phát lại bằng chứng đã lưu |
| `manifest.json` | Hash các tệp nháp |

Xuất lại PDF nháp (cần matplotlib và font DejaVu Sans):

```bash
python3 scripts/export_submission.py
```

Số liệu đáng chú ý của giai đoạn này: task-aware dev 72 lượt cho 45 pass, 23 fail, 4 E; B1, A1, A2
cùng 15/24 pass, chưa chứng minh tự sửa cải thiện. Kiểm chứng mã nguồn sạch: 177 test, validator
32 ca và CLI đạt (`results/dev-acceptance-20261116/source-check-final/`).
