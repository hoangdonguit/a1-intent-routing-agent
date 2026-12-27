# Lịch sử phát triển

Tóm tắt các phiên bản đã thử, kể cả hướng thất bại. Chi tiết gốc (nhật ký từng đợt, mã thử nghiệm, kết quả trung gian) đã gỡ
khỏi repo ngày 28/12/2026 để repo gọn; phần đã từng commit xem lại được ở commit `a02048d`. Số liệu dev không so được với eval.

## Dòng thời gian

| Giai đoạn | Việc làm | Kết quả | Rút ra |
|---|---|---|---|
| 10–12/11 | Lab, ba công cụ, 32 ca, B0 SyNET, kiểm bộ chấm | Bộ chấm phân biệt đúng cấu hình đúng và cấu hình gieo lỗi | Chấm đúng trước, chạy model sau |
| 12/11 | Chạy chính Qwen3-4B, đặc tả JSON (288 lượt) | B0 18 pass; B1, A1, A2 mỗi bên 3 pass | Batfish sập ở nhóm path nên 72 lượt là E, giữ nguyên |
| 13–14/11 | Chạy chính Qwen3-4B, câu tiếng Việt (216 lượt) | 35 pass / 178 fail / 3 E, 0 lượt sửa thành công | Model 4B quá yếu |
| 15/11–7/12 | Nhiều hướng cho eBGP: IR quyết định, sửa từng trường, controller, 7B hybrid (72 lượt dev: 21 pass / 21 fail / 30 E) | Có ca sửa được nhưng chưa ổn định; nhiều lỗi do bộ ghép chứ không do model | Tách "quyết định" của model khỏi "chép lệnh" của chương trình |
| 7/12 | Fresh-choice v1, 7B, 72 lượt dev | 18 pass / 54 fail: chỉ static pass | Prompt thiếu quy tắc giao thức |
| 8–11/12 | v2–v8: sửa prompt, thêm bảng liên kết router, prompt sửa eBGP | path_01: 7B 0/9, 14B 9/9 | Giới hạn nằm ở cỡ model, chuyển sang 14B |
| 11/12 | v9 (L1) và v10 (L2) với 14B trên dev | static, OSPF, path 18/18 mỗi nhóm; eBGP 0/18 ở L1, 18/18 ở L2 | Một câu quy tắc FRR quyết định eBGP; câu này gần đáp án nên luôn công bố |
| 11–12/12 | v11 (L0), v12 (kiểm liên kết peer), v13 (4B, 7B ở L2) | eBGP L0 0/18; v12 0/18; 4B và 7B vẫn yếu ở eBGP | Chọn 14B, khóa giao thức |
| 12–22/12 | P1 trên eval (L1 và L0) | 9 / 8 / 12 trên 54 lượt cho B1 / A1 / A2 | Dev không có ca đi vòng, eval có 15/18: lỗi thiết kế tập dev |
| 20–22/12 | Thiết kế P2 trên ext-dev, khóa, kiểm định trên holdout | A2: 6 → 27 trên 36 lượt | Phản hồi phải chỉ ra router sai và nút cần tới |
| 23–28/12 | P2 trên eval, bỏ next hop, eBGP eval, bảng cost OSPF, 17 ca mới, mạng 6 router | Xem [PHAN_TICH_KET_QUA.md](PHAN_TICH_KET_QUA.md) | Bảng cost OSPF không giúp, giữ kết quả âm |

## Các hướng đã thử và bỏ

- **Cho model viết thẳng lệnh BGP:** sai cú pháp và tự làm neighbor với chính mình. Thay bằng quyết định dạng JSON.
- **Phản hồi chỉ kiểm next hop có kề hay không:** không đủ, vì lỗi phổ biến nhất là next hop hợp lệ nhưng sai hướng.
- **Kiểm liên kết peer eBGP trong phản hồi (v12):** 0/18, không giúp.
- **Bảng tổng cost OSPF:** 9/15 so với 10/15, không có bằng chứng giúp. Lỗi thật là lệnh `ip ospf cost` đặt ngoài khối interface.

## Quyết định giữ nguyên suốt đồ án

1. Kết quả chính Qwen3-4B không sửa, không chạy lại để lấy số đẹp hơn.
2. Oracle và cấu hình tham chiếu độc lập với LLM, không lọt vào payload.
3. Không chỉnh prompt theo eval rồi báo eval là kết quả độc lập. P2 được kiểm định trên holdout riêng.
4. Chỉ pass khi đủ bằng chứng; bất đồng Batfish và lab được giữ là E.
