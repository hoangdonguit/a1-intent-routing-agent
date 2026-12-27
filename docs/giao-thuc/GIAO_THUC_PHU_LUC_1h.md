# Phụ lục giao thức 1h — hạng mục 5 (bộ ca mới extension-2) và kiểm định hạng mục 3

Khai báo 2026-12-25, trước mọi lần gọi model trên các ca này và trước khi chạy kiểm soát. Khóa hash:
`docs/GIAO_THUC_PHU_LUC_1h.lock.json`.

## Bộ ca extension-2 (`data/extension2/`, `scripts/build_extension2_benchmark.py`, seed 539)

| Nhóm | Topology | Ca | Cách sinh |
|---|---|---|---|
| static | sixrouter (vòng R1..R6 + dây R2–R5; host ở R1/R4/R6) | 6 | 2–3 cặp host, mỗi cặp một đường router không lặp (≤5 router), hai chiều cùng router |
| path_regression | sixrouter | 6 | 1–2 cặp chính đi đường dài hơn ngắn nhất; cặp còn lại là regression (đường ngắn nhất), route có sẵn trong base |
| ospf | triangle3 | 5 | các kịch bản OSPF của `scripts/build_extension_benchmark.py` chưa ca nào dùng (hết: chỉ còn 5) |

- Chưa model nào thấy các ca này. Không trùng `data/benchmark` hay `data/extension` (fingerprint).
  `tests/test_extension2_benchmark.py` 4/4 (contract, không trùng, sinh lại trùng byte, topology).
- **Lệch kế hoạch (công bố):** kế hoạch ban đầu là topology mới 4–5 router có cả OSPF. Đã đổi thành sixrouter,
  topology đã có lab (dùng cho eBGP) nhưng chưa từng dùng cho static/path. Lý do: bộ chấm đã khóa chỉ hỗ trợ kiểm tra
  interface OSPF trên triangle3 (`src/a1_intent_routing/batfish.py`: "OSPF interface policy outside triangle3 pending
  calibration" ⇒ unsupported ⇒ environment_error; lab tester coi `eth3` là interface nối host, sai với R2/R5 của
  sixrouter). Một topology mới cần định nghĩa Containerlab, runner lab và bộ chấm v2, không làm được mà không sửa
  bộ chấm. Vì vậy OSPF mới chỉ có trên triangle3 và chỉ 5 ca.
- Đáp án tham chiếu sinh bằng `build_benchmark.references` (như extension 1). Chúng còn UNVERIFIED cho đến khi qua
  kiểm soát.

## Kiểm soát (`scripts/extension2_controls.py`, không gọi model)

Cùng bộ chấm đã khóa (`ops/ext2_common.py` chỉ thêm các ca extension-2 vào manifest gộp). Tiêu chí v2, cố định
trước: dùng được ⇔ reference pass VÀ base không pass VÀ base có ít nhất một check fail rõ ràng. Ca không đạt bị loại
và được báo cáo. Kết quả: `runs/extension2-controls-20261225-01/summary.json`.

## Các hàng (mỗi hàng chạy một lần, không chỉnh gì theo kết quả)

| Hàng | Ca | Phương pháp | Lượt | Quỹ đạo | Câu hỏi |
|---|---|---|---|---|---|
| P2-triOSPF | 5 OSPF mới | B1/A1/A2 | 3 | 45 | P2 trên OSPF mới |
| OSPF-cost-val | 5 OSPF mới | A2 + bảng cost | 3 | 15 | Kiểm định hạng mục 3: ghép cặp theo ca với A2 của P2-triOSPF |
| P2-six | 12 static/path sixrouter | B1/A1/A2 | 3 | 108 | P2 có tổng quát sang topology lớn hơn không |
| P1-six | cùng 12 ca | B1/A1/A2 | 3 | 108 | Đối chứng: pipeline eval L1 + ECMP v2 |

- Pipeline giữ nguyên như đã khóa: P2 = `ops/ext_v14.py`; P1 = `ops/run_fresh_choice_ext_p1h.py`; bảng cost =
  `ops/run_fresh_choice_ospf_cost_dev.py` + `src/a1_intent_routing/ospf_cost_feedback_v1.py` đúng bản đã chạy ở
  OSPF-cost-dev (không sửa sau khi thấy kết quả dev). Mỗi hàng chỉ là entry mới `ops/run_fresh_choice_ext2_*.{py,sh}`.
- Kiểm offline: dry-run prepare/freeze/check đạt cho cả 4 hàng (với file kiểm soát giả trong scratch); số quỹ đạo
  như bảng; payload ban đầu của OSPF-cost-val trùng byte với P2-triOSPF (5/5); payload six chứa topology sixrouter và
  router_links.
- Thống kê như cam kết: ghép cặp theo ca, bootstrap CI 95% theo ca, 10.000 mẫu; mẫu nhỏ (5 và 12 ca) nên công bố
  là mô tả + CI, không khẳng định ý nghĩa nếu CI chứa 0.
- Hàng đợi `ops/queue_v10.sh` (kiểm soát → P2-triOSPF → OSPF-cost-val → P2-six → P1-six; resume tối đa 10 lần/hàng).
  Dừng an toàn `ops/stop_soon_v2.sh` (như `ops/stop_soon.sh`, nhưng tách mọi `queue_vN.sh`, kể cả v10).
