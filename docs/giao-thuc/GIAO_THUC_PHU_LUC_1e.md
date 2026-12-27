# Phụ lục 1e (2026-12-23, trước khi chạy): hàng ABL-noNH và eBGP-eval

Hai hàng mới, khai báo trước khi có bất kỳ kết quả nào của chúng. Không sửa phụ lục 1, 1b, 1c, 1d hay các hàng đã đóng.
P2-eval24 (phụ lục 1d) vẫn chạy như cũ; nếu đã dừng an toàn, `ops/queue_v6.sh` chỉ resume, không đổi gì.

## Hàng ABL-noNH: A2 không đưa next hop

- **Câu hỏi:** lợi ích A2 của P2 trên holdout (static +0,75, path +1 so với P1) đến từ việc chỉ ra router lệch và
  nút kế tiếp bắt buộc, hay từ việc đưa sẵn địa chỉ next hop (gần như đáp án)?
- **Biến thể:** `src/a1_intent_routing/path_deviation_feedback_v2_nonh.py` gọi `path_deviation_feedback_v2` không sửa,
  rồi bỏ `expected.out_interface` và `expected.next_hop_address`. Giữ: router lệch, `next_node`, đường yêu cầu và
  đường quan sát, nút đã dùng, route tĩnh của chính ứng viên, cost OSPF. Đã kiểm trên payload A2 thật của P2-holdout:
  ngoài finding này, không finding nào khác chứa địa chỉ next hop. `router_links` trong payload đầu vẫn liệt kê liên kết.
- **Mã:** `ops/run_fresh_choice_ablation_nonh.{py,sh}`. Pipeline `ops/ext_v14.py` không sửa; chỉ thay module
  finding, lọc nhóm static/path, chỉ phương pháp A2.
- **Dữ liệu:** 8 ca ext_holdout static/path (kiểm soát `results/extension-controls-v2-20261221.json`), 3 lượt,
  24 trajectory, trần 144 call. Chạy đúng một lần.
- **So sánh:** ghép cặp theo ca với A2 của P2-holdout (`runs/fresh-choice-ext_holdout_v14-20261221-01`) trên cùng
  8 ca. Payload đầu trùng byte với P2-holdout (đã kiểm 8/8), nên vòng 0 cùng đầu vào; khác biệt chỉ đến từ phản hồi.
- **Đọc kết quả (khai báo trước):** nếu ABL-noNH gần bằng P2 thì lợi ích chủ yếu do định vị; nếu gần P1 thì lợi ích
  chủ yếu do đưa next hop, và báo cáo phải nói phản hồi P2 gần như là đáp án. Mọi kết quả đều được giữ.

## Hàng eBGP-eval: 6 ca eBGP eval với 14B ở mức L2

- **Mục đích:** lấp khoảng trống "eBGP eval chưa chạy với 14B". Là **hậu kiểm**: ca eval đã được xem.
- **Mức gợi ý L2:** prompt `bgp-fresh-host-source-v5` như dev v10. Câu FRR thêm vào được viết sau khi xem lỗi dev và
  gần như là gợi ý đáp án. Báo cáo phải ghi rõ "L2, gần đáp án" bên cạnh mọi con số của hàng này.
- **Mã:** `ops/run_fresh_choice_ebgp_eval.{py,sh}`, pipeline `ops/ext_v14.py` không sửa: `router_links`, prompt sửa
  `bgp-atomic-repair-v2`, deadline 5400 s mỗi call, A2 dùng finding sẵn có (finding đường đi không áp cho eBGP).
  System prompt và options của payload đầu trùng với dev v10 (đã kiểm).
- **Dữ liệu:** 6 ca `evaluation_ebgp_prefix_01..06`, đều qua kiểm soát (`results/eval-controls-v2-20261222.json`).
- **Quy mô:** **1 lượt** mỗi ca/phương pháp, 18 trajectory, trần 78 call. Đây là **lệch khỏi cam kết 3 lượt**, vì thời
  gian máy (call eBGP 14B mất khoảng 10–15 phút, trung vị 822 s ở dev v10). Cơ sở: ở temperature 0, trạng thái cuối
  giống nhau giữa 3 lượt ở 36/36 nhóm ca–phương pháp của P2-holdout, cấu hình ứng viên giống nhau ở 30/36. Ở M1-L1
  trạng thái khác nhau ở 5/54 nhóm. Phải công bố.
- **So sánh:** B1/A1/A2 trong hàng, theo ca. Không có hàng eval eBGP 14B nào khác để ghép; dev v10 chỉ để tham khảo.

## Thứ tự chạy và dừng an toàn

- `ops/queue_v6.sh`: kiểm hash phụ lục này → hoàn tất P2-eval24 → ABL-noNH → eBGP-eval. Runner dừng vì E thì tự
  `resume`, tối đa 10 lần mỗi hàng (sửa 2026-12-23 07h, trước khi chạy queue_v6: queue_v5 đã dừng sau 3 lần vì 3 bất
  đồng Batfish/lab ở `evaluation_ospf_03--A2--0` vòng 4, `evaluation_ospf_06--B1--1`, `evaluation_ospf_06--A1--1`:
  lab thấy đúng đường yêu cầu, Batfish thấy đường khác). Mỗi lần resume chỉ đi tiếp sang trajectory sau; E giữ nguyên là
  E, không chạy lại, không chấm lại, không chọn bên.
- `ops/stop_safe.sh [case|traj]`: tách hàng đợi (không tự resume), chờ hết ca (hoặc hết trajectory) hiện tại, rồi
  tạo STOP ở ranh giới trajectory, khi không có lượt sinh nào đang chạy. Như vậy không cắt luồng sinh, không tạo lượt
  bị ngắt. Runner khôi phục lab rồi thoát. Lần chạy sau tiếp tục từ trajectory chưa bắt đầu.

## Thống kê

Như giao thức gốc: theo ca, bootstrap CI 95% 10.000 mẫu, seed 539, sign test, công bố mẫu số và E.

## eBGP-eval v2 (bổ sung 2026-12-23 tối, trước mọi lần chạy hàng v2)

- **Sự cố ở lần chạy -01** (`runs/fresh-choice-eval_ebgp-20261223-01`, đóng, giữ nguyên): 2/2 trajectory đầu
  (`ebgp_prefix_01` B1--0, A1--0) thành E `operation_blocked`. Nguyên nhân là lỗi lắp ghép, không phải model hay lab:
  chuỗi chấm eBGP `ops/fresh_bgp_dev.py` cố định split `dev` (`case_scope` → `StopIteration` không thông báo), và
  `bgp_hybrid_eval.load_case` từ chối mọi ca ngoài 2 ca eBGP dev. Lần chạy thử offline không đi tới bước chấm nên không
  phát hiện. Hai E đó được công bố; không tính vào hàng v2.
- **Sửa** (file mới `ops/run_fresh_choice_ebgp_eval_v2.{py,sh}`, import hàng -01 không đổi): `public_data`, `case_scope`
  và `load_case` đọc ca theo split của chính nó. Bộ chấm giữ như dev v10 (hybrid: syntax, Batfish, lab, `bgp_export_tester`).
  Bộ chấm chính thức không dùng được vì thiếu `bgp_export_tester`, mà khâu nhận ứng viên eBGP bắt buộc phải có (đã kiểm
  offline: thiếu tool này thì `full_pass` luôn sai). Đã kiểm offline: `case_scope` của ca dev không đổi (e7e92153…).
- **Kiểm soát bộ chấm hybrid trên 6 ca eval** (`scripts/eval_ebgp_hybrid_controls.py`, không gọi model): tham chiếu
  pass, cấu hình nền fail. Ca nào không đạt thì hàng v2 không freeze/run (chặn trong code); khi đó dừng để xem xét.
- **Còn lại giữ nguyên như hàng eBGP-eval ở trên:** L2, 1 lượt, 18 trajectory, cùng prompt/options/model.
- **Chạy:** `ops/queue_v7.sh` (kiểm hash → kiểm soát hybrid → setup → run, tự resume tối đa 10 lần khi E).
