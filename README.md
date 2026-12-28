# A1 – Sinh cấu hình định tuyến từ intent, có kiểm chứng tự động và tự sửa

| | |
|---|---|
| Môn học | NT539 – AI ứng dụng trong mạng và truyền thông |
| Nhóm | 12 |
| Giảng viên hướng dẫn | PGS.TS. Lê Kim Hùng |
| Thành viên | Hoàng Xuân Đồng (23520297)<br>Nguyễn Trường Huy (23520639) |

Hệ thống nhận intent định tuyến IPv4 bằng tiếng Việt và dùng LLM Qwen chạy cục bộ để sinh cấu hình
FRRouting (FRR) cho từng router. Cấu hình được kiểm chứng bằng ba công cụ thật, và agent được tự sửa
tối đa 5 lần.

Bốn phương pháp được so sánh trên cùng đầu vào và cùng bộ chấm:

| Mã | Cách sinh | Phản hồi sau mỗi vòng |
|---|---|---|
| B0 | SyNET gốc (bộ giải SMT), không dùng LLM | Không có |
| B1 | Qwen sinh một lần | Không có (vẫn được chấm đầy đủ) |
| A1 | Agent sinh, kiểm chứng, tự sửa | Chỉ chuỗi `FAIL` |
| A2 | Agent sinh, kiểm chứng, tự sửa | Lỗi có cấu trúc: công cụ, thiết bị, thuộc tính, kỳ vọng, quan sát |

## Kết quả chính

Model Qwen2.5-14B chạy cục bộ, số lượt pass:

| Tập ca | B1 | A1 | A2 | A2 − B1 theo ca, CI 95% |
|---|---|---|---|---|
| Eval, bản đầu P1 (18 ca) | 9/54 | 8/54 | 12/54 | mọi nhóm chứa 0 |
| **Holdout, bản cải tiến P2 (12 ca)** | 6/36 | 6/36 | **27/36** | **+0,58 [0,33; 0,83]** |
| Mạng 6 router, P2 (12 ca) | 0/36 | 0/36 | 13/36 | +0,36 [0,11; 0,61] |
| OSPF mới, P2 (5 ca) | 3/15 | 3/15 | 10/15 | +0,47 [0,20; 0,80] |
| eBGP eval (6 ca) | 15/18 | 15/18 | 15/18 | 0 [−0,33; 0,33] |

- Vòng tự sửa có ích khi phản hồi chỉ ra **router đi lệch đầu tiên và nút cần tới**. Phản hồi chỉ có `FAIL` hầu như không giúp.
- Bỏ địa chỉ next hop khỏi phản hồi, A2 vẫn đạt 21/24 so với 24/24. Phản hồi rút gọn vẫn nêu router đi lệch và nút kế tiếp.
- Đổi lại, trên holdout A2 tốn khoảng 3,2 lần thời gian và 3,8 lần token vào so với B1.
- B0 (SyNET) giải trọn static, nhưng không hỗ trợ OSPF và eBGP trong đồ án này.

Bảng đầy đủ, gồm Qwen3-4B và các lượt lỗi môi trường: [results/README.md](results/README.md).

## Giới hạn

- Mẫu nhỏ: 4–6 ca mỗi nhóm, hai sơ đồ mạng.
- Phản hồi P2 tính sẵn next hop từ yêu cầu và sơ đồ mạng (không dùng đáp án), nên công cụ làm thay một phần suy luận.
- OSPF phải đi vòng còn yếu: ba ca loại này trên holdout đều fail, vì model đặt sai chỗ hoặc bỏ qua lệnh `ip ospf cost`.
- Các kết quả 14B dùng đặc tả JSON; câu tiếng Việt chỉ chạy với Qwen3-4B. eBGP dùng gợi ý gần đáp án.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `src/a1_intent_routing/` | Lõi: ba công cụ kiểm chứng, bộ điều khiển, bộ tạo phản hồi |
| `ops/` | Trình chạy thí nghiệm ([bảng hàng chạy](ops/README.md)) |
| `scripts/` | Dựng và kiểm bộ ca, chấm, thống kê, demo |
| `prompts/` | Prompt có phiên bản |
| `data/` | [32 ca chính](data/benchmark/README.md), 24 ca `extension`, 17 ca `extension2`, 3 ca pilot `dev` |
| `reference_configs/` | Cấu hình tham chiếu của 3 ca pilot, lab dùng để khởi động |
| `topologies/`, `labs/` | Sơ đồ mạng và lab Containerlab ([triangle3](labs/triangle3/README.md), [sixrouter](labs/sixrouter/README.md)) |
| `configs/`, `schemas/`, `tools/` | Phiên bản ghim, lược đồ JSON, SyNET |
| `results/` | [Kết quả chốt](results/README.md) |
| `docs/` | [Báo cáo, kiến trúc, giao thức, phân tích](docs/README.md) |
| `tests/` | Kiểm thử |

Không đưa lên Git: `runs/` (bằng chứng thô), `models/`, `references/` (đề, proposal, slide môn học).

## Bắt đầu nhanh

Không cần lab, model hay sudo:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
python3 scripts/validate_benchmark.py
python3 scripts/validate_extension_benchmark.py
```

Phát lại một ca A2 tự sửa (cần thư mục `runs/` trên máy đã chạy):

```bash
python3 scripts/demo_fresh_choice.py runs/fresh-choice-ext_holdout_v14-20261221-01 extension_path_regression_01--A2--0
```

Chạy lab và model: [môi trường](docs/MOI_TRUONG.md), [tái lập thí nghiệm](docs/huong-dan/tai-lap-thi-nghiem.md),
[xử lý sự cố](docs/huong-dan/xu-ly-su-co.md). Báo cáo: `docs/bao-cao/BaoCao_A1_Nhom12.docx`.
