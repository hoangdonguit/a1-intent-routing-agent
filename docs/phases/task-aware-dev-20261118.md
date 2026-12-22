# Readiness đạt và đối chứng dev mới — 2026-11-18

Readiness03 đã hoàn thành: 8/8 reference full pass; 8/8 lỗi gieo được phát hiện đúng ở Batfish và lab; final restore pass. Không gọi model. Audit lưu hash source và evidence tại [audit.json](../../results/dev-readiness-completed-20261117/audit.json). References tái sử dụng đúng byte/hash từ workflow02, không tính là tám lần chạy mới.

Đã chuẩn bị và khóa 72 lượt dev: 8 ca × B1/A1/A2 × 3 repeat. Chưa sinh model hoặc có kết quả mới. Static/path dùng prompt v1; OSPF dùng v4; BGP dùng v9 và thông tin kết nối công khai. Chọn theo nhóm tác vụ công khai, áp dụng giống nhau cho cả ba phương pháp. Đây là một recipe tổng hợp cần đo thực tế, không ghép kết quả tốt nhất từ run cũ; chênh lệch với run cũ không chứng minh tác dụng của riêng một thay đổi.

B1 chỉ một lần sinh; A1 chỉ nhận FAIL; A2 nhận lỗi có cấu trúc kèm chỉ dẫn sửa. Hai agent tối đa năm lần sửa. Cùng request đầu, model/options trên từng ca; context12288, output3072, timeout HTTP900giây. Tối đa312 model calls. Thời gian toàn batch có thể nhiều giờ; timeout mỗi call không phải dự báo thời gian hoàn thành. Không dùng eval để chọn prompt. Giữ nguyên 216 Vietnamese và 288 structured gốc.

## Chạy trong Terminal riêng

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python ops/run_task_aware_dev.py run
```

Cần sudo cho lab sạch. Phần prepare/check không cần sudo đã chạy đạt. Khi batch đã bắt đầu, không sửa source/prompt/input đã khóa. Kết quả ở `runs/dev-task-aware-controlled-20261118`, manifest và freeze lưu cùng phạm vi runs. Log `terminal.log`; không chạy song song topology khác.

## Dừng và tiếp tục

Chạy stop từ Terminal khác, đợi lệnh hoàn tất rồi check; không tắt máy khi stop còn chạy. Stop có thể chờ tool/restore hoàn tất.

```bash
sudo runs/batfish-venv/bin/python ops/frozen_run_control.py stop --run runs/dev-task-aware-controlled-20261118
sudo runs/batfish-venv/bin/python ops/frozen_run_control.py check --run runs/dev-task-aware-controlled-20261118
```

Chỉ tắt máy khi check xác nhận không có runner đang chạy, không có lượt dở và restore đạt. Sau mở máy:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python ops/frozen_run_control.py check --run runs/dev-task-aware-controlled-20261118
sudo runs/batfish-venv/bin/python ops/frozen_run_control.py resume --run runs/dev-task-aware-controlled-20261118
```

Nếu mất điện giữa lượt, giữ hồ sơ dở và kiểm tra blocker trước; không xóa trạng thái để ép resume. Chưa nghiệm thu môi trường máy sạch. Sau batch: báo từng nhóm/mode, mốc1/3/5, token/thời gian, lỗi môi trường và bootstrap theo cụm ca; chỉ sau đó chốt phiên bản để re-evaluation riêng các ca đã xem.

Kiểm chứng phần mềm: 164 unit/contract test và 11 ops test đạt; source-only package có benchmark contract và CLI đạt. Đây không thay thế lab thật. BGP01 demo fail→feedback→repair→fullpass đã có; BGP02 vẫn fail sau đủ năm lần sửa, giữ nguyên kết quả âm tính.
