# Phụ lục giao thức 1f — hạng mục 3: phản hồi cơ chế cost OSPF (hàng OSPF-cost-dev)

Khai báo 2026-12-24, trước mọi lần gọi model của hàng này. Khóa hash: `docs/GIAO_THUC_PHU_LUC_1f.lock.json`.

## Câu hỏi

Ở P2, A2 OSPF đi vòng vẫn fail trên ext-dev (`extension_ospf_04`, `_08`): model đặt `ip ospf cost` sai chiều hoặc sửa
được một luồng nhưng làm hỏng luồng khác (vd. `runs/fresh-choice-ext_dev_v14_ospf-20261221-01/trials/extension_ospf_04--A2--0`,
vòng 2: R1→R3→R2 rẻ nhất, nhưng H2→H1 R2→R3→R1 = 1+10 = 11 > R2→R1 = 10). Hỏi: nếu A2 được báo cơ chế cost (mỗi
chặng, interface ra, cost, đường thay thế rẻ hơn hoặc bằng, luồng khác dùng chung interface) thì có sửa được không?

## Can thiệp (chỉ khác P2 ở điểm này)

- `src/a1_intent_routing/ospf_cost_feedback_v1.py` (`ospf-cost-constraints-v1`). Thuần offline. Đầu vào: cấu hình ứng
  viên, topology public, danh sách traffic public (`required_path`). Không dùng oracle, reference, case id hay kết quả
  bộ chấm. Đọc interface nào chạy OSPF (network/`ip ospf area`, trừ passive), cost (mặc định 10, khớp lab: `"cost": 10`
  trong bằng chứng lab), liệt kê mọi đường router không lặp. Báo một luồng khi đường yêu cầu không rẻ nhất chặt (đường
  khác rẻ hơn hoặc bằng ⇒ sai đường hoặc multipath) hoặc có link của đường yêu cầu không chạy OSPF. Không viết lời giải.
  Không phải bộ chấm: pass/fail vẫn do evaluator chính thức.
- Chèn vào thông điệp sửa của A2 (nhóm OSPF), ngay sau các finding `path_deviation`, tối đa 4 finding; tổng lỗi vẫn cắt ở 8
  như P2. B1/A1 không đổi (hàng này không chạy B1/A1).
- Entry `ops/run_fresh_choice_ospf_cost_dev.{py,sh}`; `ops/ext_v14.py` import không sửa.

## Kiểm tra offline trước khi chạy

- Test `tests/test_ospf_cost_feedback_v1.py` 6/6 (mặc định, một chiều sửa, rẻ nhất chặt, bằng cost, passive, không OSPF).
- Đối chiếu với phán quyết chính thức đã lưu (bộ phân tích không dùng phán quyết): vòng pass ⇔ không có finding,
  84/84 vòng OSPF của P2-dev-OSPF + P2-holdout, 95/95 vòng OSPF của P2-eval24. Việc kiểm trên eval chỉ để kiểm độ đúng
  của bộ phân tích; không chọn hay chỉnh gì theo nó. Ghi nhận (chẩn đoán, không chấm lại): ở 3 vòng E bất đồng
  Batfish/lab (`evaluation_ospf_03--A2--0` vòng 4, `evaluation_ospf_06--B1--1`, `--A1--1` vòng 0) bộ phân tích thấy
  đường trực tiếp rẻ hơn đường yêu cầu, tức đồng ý với Batfish. Các E này vẫn giữ là E.
- Dry-run prepare/freeze/check: 4 ca (`extension_ospf_04/05/07/08`), A2, 3 lượt, 12 quỹ đạo, max_calls 72; payload ban
  đầu trùng byte với P2-dev-OSPF (4/4). Áp `next_payload` của entry lên vòng 2 đã lưu của `extension_ospf_04--A2--0`:
  thêm đúng 1 finding (H2→H1) sau `path_deviation`, các message khác giữ nguyên.

## Hàng chạy

| Hàng | Ca | Phương pháp | Lượt | Quỹ đạo | So với |
|---|---|---|---|---|---|
| OSPF-cost-dev | ext_dev OSPF 04/05/07/08 | A2 | 3 | 12 | A2 của P2-dev-OSPF (1 lượt, cùng ca) |

- Đây là hàng **dev**: được phép dùng để quyết định có đưa can thiệp này sang kiểm định không. Ca 05/07 đã pass ở vòng 0
  với P2, nên chỉ 04/08 đo được tác động; mẫu rất nhỏ, chỉ mô tả, không kiểm định.
- Kiểm định (nếu làm) chỉ trên ca OSPF mới của hạng mục 5, chưa model nào thấy. Holdout extension và 24 ca eval đã bị
  xem, không dùng để kiểm định can thiệp này.
- Dừng an toàn: `ops/stop_safe_v2.sh traj` (bản v2 vì `ops/stop_safe.sh` đã khóa không biết hàng mới, và chế độ `case`
  của nó chờ B1/A1/A2×3 nên sẽ treo trên hàng chỉ có A2). Hàng đợi: `ops/queue_v8.sh` (resume tối đa 10 lần).
