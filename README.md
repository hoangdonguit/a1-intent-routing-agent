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

## Trạng thái

- Đã hoàn tất các lượt chạy chính và phân tích (cập nhật 22/12/2026); kết quả âm được giữ nguyên.
- Báo cáo: `docs/bao-cao/BaoCao_A1_Nhom12.docx`.
- Nhật ký tiến độ: [docs/TIEN_DO.md](docs/TIEN_DO.md).

## Kết quả chính

### 1. Pipeline ban đầu (P1) trên 24 ca đánh giá

Phiên bản được khai báo và khóa hash trước khi chạy.

- Qwen2.5-14B: B1, A1, A2 lần lượt đạt 9/54, 8/54, 12/54 lượt pass. Mọi CI 95% theo ca đều chứa 0, sign test p = 1.
- Qwen3-4B (model chính) gần như không giải được: static 3/18, OSPF và eBGP 0/18.
- Tài liệu: [phân tích](results/fresh-choice-eval-l1-analysis-20261220.json) ·
  [chỉ số](results/fresh-choice-eval-l1-metrics-20261221.json) ·
  [chẩn đoán](docs/CHAN_DOAN_EVAL_L1.md).

### 2. Chẩn đoán và pipeline P2

- Tập dev không có ca phải đi đường vòng, trong khi 15/18 ca đánh giá có.
- Phản hồi cũ chỉ nêu triệu chứng, nên agent lặp lại cấu hình cũ.
- Pipeline P2 bổ sung:
  - kiến thức về đường vòng trong prompt;
  - phản hồi A2 chỉ ra router lệch đường đầu tiên và next hop cần dùng;
  - chính sách ECMP v2.

### 3. Kiểm định P2 trên 12 ca holdout

Các ca này chưa từng được chạy trước đó; P2 được ghép cặp với P1 trên cùng ca
([giao thức](docs/GIAO_THUC_PHU_LUC_1.md), [phụ lục chốt P2](docs/GIAO_THUC_PHU_LUC_1c.md)).

| Lượt pass B1/A1/A2 (mỗi nhóm 12 lượt) | P1-holdout | P2-holdout |
|---|---|---|
| static | 3/3/3 | 3/3/12 |
| OSPF | 3/3/3 | 3/3/3 |
| path | 0/0/0 | 0/0/12 |

- A2, chênh lệch P2 so với P1 theo ca:
  - static: +0,75, CI 95% [0,25; 1];
  - path: +1,00, CI 95% [1; 1];
  - OSPF: 0;
  - gộp 12 ca (phân tích bổ sung): +0,58, CI 95% [0,33; 0,83], tốt/bằng/kém 7/5/0, sign test p = 0,016.
- B1 và A1 không đổi: cải thiện đến từ phản hồi chỉ ra chỗ sửa, không đến từ prompt.
- Ba ca OSPF phải đi vòng vẫn fail ở mọi phương pháp.
- Chi phí mỗi trajectory P2:
  - A2: 9122 token vào, 1448 token ra, 604 s;
  - B1: 2372 token vào, 512 token ra, 188 s.
- Ở temperature 0, ba lượt của cùng ca cho kết quả giống nhau nên cỡ mẫu thực là 12 ca.

- Không có lượt environment error nào trong 216 trajectory holdout.

Chi tiết: [so sánh ghép cặp](results/ext-holdout-p2-vs-p1-20261222.json), tạo bằng `scripts/compare_holdout_p2_p1.py`.

## Hạn chế

- Mẫu nhỏ: 4 ca mỗi nhóm trên holdout, một topology (triangle3).
- Phản hồi P2 tự suy next hop từ đường bắt buộc trong intent, nên công cụ làm phần lớn suy luận đường đi.
- P2 được thiết kế sau khi xem lỗi trên tập đánh giá; chưa chạy hậu kiểm P2 trên 24 ca đánh giá.
- eBGP chưa chạy trên tập đánh giá với 14B; B0 chỉ phủ 12/24 ca.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `src/a1_intent_routing/` | Lõi: codec, verifier, controller, bộ tạo phản hồi |
| `ops/` | Runner và lệnh vận hành các lượt chạy ([hướng dẫn](ops/README.md)) |
| `scripts/` | Dựng và kiểm tra benchmark, phân tích thống kê, chỉ số, demo |
| `prompts/` | Các phiên bản prompt thực nghiệm, có manifest hash |
| `data/benchmark/` | 32 ca chính: 8 dev, 24 đánh giá ([mô tả](data/benchmark/README.md)) |
| `data/extension/` | 24 ca mở rộng, chia 12 ext-dev và 12 holdout (`split-v1.json`) |
| `topologies/`, `labs/` | Topology dữ liệu và lab Containerlab ([triangle3](labs/triangle3/README.md), [sixrouter](labs/sixrouter/README.md)) |
| `reference_configs/` | Cấu hình tham chiếu viết tay cho các ca dev ban đầu |
| `results/` | Kết quả tổng hợp đã chọn (JSON nhỏ) |
| `docs/` | Giao thức (`GIAO_THUC_*`), chẩn đoán (`CHAN_DOAN_*`), yêu cầu, môi trường, báo cáo |
| `tests/` | Unit test và contract test |

Không đưa vào Git: `runs/` (bằng chứng thô từng lượt), `models/`, `references/`, cache và log.

## Kiểm tra mã nguồn (không cần sudo, không gọi model)

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
python3 -m unittest discover -s ops -p 'test_*.py'
python3 scripts/validate_benchmark.py
python3 scripts/validate_extension_benchmark.py
```

- Ba test trong `tests/test_bgp_offline_policy_probes.py` cần `pybatfish`; chạy bằng Python của venv Batfish (`runs/batfish-venv/bin/python`).
- Unit test và contract test không thay cho kiểm chứng trên lab thật.

## Phân tích lại từ bằng chứng đã lưu

Các lệnh sau chỉ đọc `runs/` (không gọi model, không cần lab):

```bash
python3 scripts/analyze_fresh_choice.py runs/<thư-mục-run> --out <tệp-mới>.json
python3 scripts/metrics_fresh_choice.py runs/<thư-mục-run> --out <tệp-mới>.json
cd scripts && python3 compare_holdout_p2_p1.py ../runs/<p1-holdout> ../runs/<p2-holdout>
python3 scripts/demo_fresh_choice.py runs/<thư-mục-run> <mã-trajectory>
```

Chạy lab và model cần sudo, Docker, Containerlab, Batfish và Ollama; xem
[môi trường](docs/environment.md), [tái lập thí nghiệm](docs/reproducibility/experiments.md)
và [kiến trúc](docs/architecture.md).

## Tài liệu liên quan

- Yêu cầu và cam kết: [docs/YEUCAU_DOAN.md](docs/YEUCAU_DOAN.md), [docs/requirements.md](docs/requirements.md), [docs/source-review.md](docs/source-review.md).
- Giao thức đánh giá: [docs/GIAO_THUC_DANH_GIA.md](docs/GIAO_THUC_DANH_GIA.md) và các phụ lục `docs/GIAO_THUC_PHU_LUC_1*.md`.
- Chẩn đoán: [V3](docs/CHAN_DOAN_V3.md), [eval L1](docs/CHAN_DOAN_EVAL_L1.md), [fresh-choice](docs/CHAN_DOAN_FRESH_CHOICE.md), [phạm vi B0](docs/B0_COVERAGE.md).
- Hồ sơ giai đoạn trước (tháng 11/2026): [nghiệm thu](docs/acceptance/README.md), [xử lý sự cố](docs/troubleshooting/README.md), [bộ nộp nháp](docs/submission/README.md), `docs/phases/`.
