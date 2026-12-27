# Phụ lục 1c (2026-12-21): chốt P2 không sửa, khai báo P2-holdout trước khi chạy

## Quyết định chốt P2

Phụ lục 1 cho phép sửa P2 một lần sau khi chạy P2-dev. Người dùng chọn **không dùng lần sửa này**, để P2-holdout chạy nối ngay sau P2-dev, không để máy nghỉ giữa hai hàng.

Khi chốt, P2-dev mới có kết quả một phần, đã ghi trong `docs/TIEN_DO.md`:
- static: 4/4 ca pass;
- OSPF: 2/4 ca pass (05, 07; cả hai không đi vòng);
- path: path_02 fail, A2 dừng ở E;
- path_03, 04, 08 chưa chạy.

P2-holdout dùng đúng code, prompt và tham số của P2-dev. Hash của các file này khớp `docs/GIAO_THUC_PHU_LUC_1.lock.json`.

## Hàng P2-holdout

- **Mã chạy:** `ops/run_fresh_choice_ext_v14h.{py,sh}`.
- **Dữ liệu:** 12 ca ext_holdout, gồm 4 static, 4 OSPF, 4 path. Chọn theo tiêu chí kiểm soát v2.
- **Quy mô:** 3 lượt mỗi ca, tổng 108 trajectory.
- **Ghép cặp:** theo ca với P1-holdout v2. Đây là kết quả chính của cải tiến.

## Hàng đợi `ops/queue_v3.sh`

Chạy theo thứ tự:
1. Chờ P1-holdout v2 xong.
2. Chạy nốt P2-dev bằng `resume`.
3. Chạy P2-holdout.

Khi runner dừng vì `environment_error` (dừng để xem xét), hàng đợi tự `resume`, tối đa 3 lần mỗi hàng. E vẫn tính là E, không chấm lại. Quá 3 lần thì hàng đợi dừng và chờ người xem.
