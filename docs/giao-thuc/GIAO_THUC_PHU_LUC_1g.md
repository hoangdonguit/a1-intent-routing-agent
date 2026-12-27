# Phụ lục giao thức 1g — eBGP-eval lượt 2–3, hàng đợi dài, lệnh dừng sửa lỗi

Khai báo 2026-12-24, trước mọi lần gọi model của hàng eBGP-eval-r23. Khóa hash: `docs/GIAO_THUC_PHU_LUC_1g.lock.json`.

## eBGP-eval-r23

- Mục đích: đưa eBGP-eval về đúng cam kết 3 lượt/ca/phương pháp. Lượt 1 = `runs/fresh-choice-eval_ebgp-20261223-02`
  (đã xong 18/18). Hàng này chạy lượt 2–3 ở thư mục mới `runs/fresh-choice-eval_ebgp-20261224-03`
  (khóa quỹ đạo `--0`/`--1` ở đây = lượt 2/3).
- `ops/run_fresh_choice_ebgp_eval_r23.{py,sh}` import nguyên `ops/run_fresh_choice_ebgp_eval_v2.py`: cùng 6 ca, model,
  prompt L2, tùy chọn sinh, bộ chấm hybrid và điều kiện kiểm soát hybrid. Chỉ đổi thư mục và repeats=2 (36 quỹ đạo,
  max_calls 156).
- Kiểm offline: prepare/freeze/check đạt; payload ban đầu trùng byte với run -02 ở 6/6 ca, nên gộp theo ca với run -02
  được. Gộp: 3 lượt/ca/phương pháp, thống kê như cam kết (bootstrap theo ca), ghi rõ lượt 1 và lượt 2–3 chạy ở hai lần khác nhau.
- Hậu kiểm trên eval đã xem; chạy một lần, không chỉnh gì theo nó. Kết quả lượt 1 đã biết trước khi chạy lượt 2–3 (công bố).

## Hàng đợi và dừng

- `ops/queue_v9.sh`: chạy nốt OSPF-cost-dev (phụ lục 1f, không đổi) rồi eBGP-eval-r23; resume tối đa 10 lần/hàng như v6–v8.
- `ops/stop_soon.sh [trễ]`: thay `ops/stop_after_round.sh` (không sửa file cũ). Sửa hai lỗi: `pgrep -f <mẫu>` của bản cũ
  khớp chính dòng lệnh của nó nên không bao giờ thấy runner thoát (treo); bản cũ không tách queue nên queue có thể
  resume lại sau STOP. Bản mới: (tùy chọn) ngủ, tách queue_v5..v9, tìm hàng có restore pending, đợi lượt sinh đang chạy
  ghi xong `raw-response.json` rồi tạo STOP (không cắt luồng sinh nào), đợi runner thoát và in trạng thái an toàn.
  Đã thử DRY trên hàng đang chạy.
