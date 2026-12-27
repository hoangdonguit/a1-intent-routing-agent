# Tiến độ

Cập nhật: 2026-12-28. Lịch sử đầy đủ: [LICH_SU_PHAT_TRIEN.md](LICH_SU_PHAT_TRIEN.md).

## Trạng thái

Mọi hàng thí nghiệm đã đóng, không có gì đang chạy. Bảng số chốt: [results/README.md](../results/README.md).
Phân tích: [PHAN_TICH_KET_QUA.md](PHAN_TICH_KET_QUA.md).

- Hàng cuối, A2 của P1 trên mạng 6 router: 0/36, 0 E. So với A2 của P2: +0,36 [0,11; 0,61], p = 0,0625 (hiệu ứng gộp).

## Đã làm (28/12/2026)

- **Báo cáo nộp** `docs/bao-cao/BaoCao_A1_Nhom12.docx`: điền toàn bộ số cuối, giữ định dạng, 10 trang nội dung.
- **Báo cáo chi tiết** `BaoCao_A1_Nhom12_ChiTiet.docx`: bảng chỉ số cho mọi hàng đánh giá 14B, thêm mục 7.4–7.6
  (câu hỏi khó và kiến thức nền).
- **Kịch bản** `KichBan_ThuyetTrinh_A1.docx`: dựng lại theo khuôn báo cáo, điền phần kết quả.
- **Slide Canva**: cập nhật slide 13, 15, 17, 18, 19.
- **Dọn repo**: bỏ mã, prompt, kết quả trung gian và tài liệu cũ; gộp `docs/`; viết lại các README.

Bản trước khi dọn: `../a1-luu-tru-truoc-khi-don-20261228.tar.gz` (không gồm `runs/`, `models/`).
Hệ quả: `check` và `resume` của các hàng đã đóng sẽ từ chối trong repo đã dọn, vì mã nguồn khác lúc khóa.
`runs/` và `models/` giữ nguyên trên máy.

## Việc còn lại của nhóm

1. Slide 17, hàng static, cột P2-holdout: ô đang hiện `3/3/2012`, sửa tay thành `3 / 3 / 12` (đặt kiểu ô là văn bản).
2. Hình sơ đồ mạng (báo cáo Hình 3, slide 9, `docs/bao-cao/graphics/topology.png`): nhãn "sixrouter (3 router)" phải là 6 router.
3. Mở ba tệp Word xem lại, cập nhật mục lục nếu số trang lệch.
4. Commit và push.

## Quyết định đang chờ

- Có chạy câu tiếng Việt với 14B (B1 và A2, khoảng 8 giờ) hay không. Hiện ghi là hướng phát triển.
