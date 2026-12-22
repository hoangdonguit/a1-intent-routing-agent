# Trạng thái ghi nhận trước mở rộng baseline/evaluator

Nội dung README trước giai đoạn hiện tại được giữ dưới đây làm bằng chứng lịch sử.
Các phát biểu “chưa có” chỉ áp dụng tại mốc cũ; dùng README và progress hiện tại để chạy sản phẩm.
Các lệnh thực thi từ root repo.

# A1 Intent Routing Agent

Sinh cấu hình định tuyến từ intent có kiểm chứng tự động.
English: Intent-Based Routing Configuration with Automated Verification.

NT539.R11 — AI ứng dụng trong mạng và truyền thông, Nhóm 12.
Hoàng Xuân Đồng (23520297), Nguyễn Trường Huy (23520639).

## Trạng thái hiện tại

Đã hoàn thành chặng 01–04: audit, khung Python, hợp đồng dữ liệu, CLI validation,
preflight, topology tam giác, ba ca dev/oracle và unit/contract tests offline.
Giai đoạn lab có deploy và smoke hạ tầng thật ngày 2026-11-10; xem mục lab bên dưới.
Đã có Ollama one-pass pilot trên dev; chưa có agent vòng sửa hoặc kết quả
đánh giá chính thức so sánh phương pháp.

- Đọc `AGENTS.md`, `docs/source-review.md`, rồi `docs/phases/01-foundation.md`.
- Foundation đã hoàn thành; dùng `docs/progress.md` để giao bước triển khai tiếp theo.
- Hướng dẫn tái lập nằm trong `docs/phases/`; prompt thực nghiệm được version hóa trong `prompts/`.
- Tài liệu gốc và bản trích xuất cho Codex đọc nằm trong `references/`, chỉ giữ local.
- ZIP học tập 76 MiB không được chép toàn bộ vào bộ khởi tạo. Ba slide R11 liên quan
  được chép nguyên bản cùng bản text; có danh mục đầy đủ ZIP để tra cứu.

## Audit chặng 01 (2026-11-10)

Đã đối chiếu nguồn và kiểm tra máy; xem [yêu cầu](../../docs/requirements.md) và
[môi trường, blocker, lệnh tái kiểm](../../docs/environment.md). Tại lần audit ngày
2026-11-10, Docker truy cập được; Containerlab/Ollama chưa có trong PATH. Kết quả audit gốc được giữ; chặng 02 bổ sung source/tests như mô tả dưới đây.

## Chạy lại kiểm tra offline

Dùng Python 3.12+, không cần cài package. Từ thư mục repo:

```sh
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 55s python3 scripts/preflight.py
timeout 10s env PYTHONPATH=src python3 -m a1_intent_routing check-inputs data/dev --oracle-dir data/oracles/dev
```

Lần kiểm tra ngày 2026-11-10 ghi nhận 14 unit/contract tests đạt. `data/dev` có đúng ba ca static, OSPF, path+regression;
lệnh cuối exit 0. Kiểm thêm oracle riêng bằng `--oracle-dir data/oracles/dev`. Có thể truyền nhiều file
`*.input.json` hoặc thư mục; `--oracle-dir DIR` chỉ dùng cho evaluator. Thành công
là `input_valid`, không chứng minh FRR/intent/connectivity đúng.

Xem [hợp đồng và kiến trúc](../../docs/architecture.md),
[bàn giao hiện tại](../../docs/progress.md). Preflight báo dependency thiếu
mà không coi đó là lỗi code. Đã có syntax_checker và lab_ping_tester pilot;
Batfish và model payload builder chưa triển khai.

## Phạm vi cuối kỳ

IPv4, static routing, OSPF, eBGP, prefix-list/route-map, đường đi và hồi quy.
Ba phương pháp: one-pass, agent phản hồi đạt/không đạt, agent lỗi có cấu trúc.
32 ca gồm 8 development + 24 evaluation; cân bằng bốn nhóm tác vụ.
Topology tam giác 3 router và đa đường 6 router chạy tuần tự.

Giai đoạn foundation chỉ xây nền tảng cho phạm vi này. Không gọi validator dữ liệu là bộ
kiểm chứng FRR/Batfish/lab. README phải được cập nhật theo kết quả thực tế.

## Git

Theo dõi code, dữ liệu benchmark, oracle, cấu hình tham chiếu, tests, docs và
kết quả tổng hợp nhỏ. `references/`, model và log thô `runs/` được giữ local.
Không xóa log thất bại; bổ sung checksum/manifest và cách lưu trữ khi chạy thật.

## Lịch sử foundation — chặng 03

Xem [dữ liệu dev](../../data/dev/README.md) và [reference configs](../../reference_configs/README.md).
Static/path+regression có base và solution thủ công, đều UNVERIFIED. OSPF
configs pending. Chưa sinh eval, gọi LLM hoặc kiểm chứng lab/routing thật.

## Bằng chứng kiểm tra foundation — chặng 04

Tái kiểm lúc 13:11 (+07:00), 2026-11-10: 14 tests đạt, ba input/oracle hợp lệ,
preflight exit 0 (báo quan sát dependency, không có nghĩa lab sẵn sàng).
CLI dùng đường dẫn input; topology lấy từ từng input. Prompt 04 đã được cập nhật
theo CLI thực tế; không có option `--topology`/`--cases`.

Tại lần tái kiểm trên, Docker client/server 29.1.3 truy cập được; RTX 2050 có 4096 MiB VRAM.
Containerlab, Ollama CLI và vtysh thiếu trong PATH; Ollama localhost:11434
không kết nối được. Batfish/FRR image, lab và inference chưa kiểm.
Backlog tại mốc foundation là chuẩn bị/pin Docker–Containerlab–FRR và lab tam giác.
Tiến độ mới được ghi riêng trong docs/progress.md; không commit/push trong foundation.
Các quan sát trên là bằng chứng lịch sử, không xác nhận môi trường hiện tại.

## Lab tam giác — triển khai và smoke hạ tầng

Ngày 2026-11-10: deploy thật R1/R2/R3 và H1/H2/H3; kiểm độc lập ghi nhận sáu
container chạy, IP/interface/gateway/forwarding đúng, FRR/vtysh hoạt động và
12 hướng ping láng giềng trực tiếp đạt. Đây không là kết quả intent/baseline.

Hướng dẫn cài binary, pull image và deploy/inspect/reset/destroy:
[labs/triangle3/README.md](../../labs/triangle3/README.md).
Containerlab 0.83.0 cài cục bộ trong runs/tools; FRR 10.7.1 và Alpine 3.24.4
được khóa bằng digest trong [image lock](../../labs/triangle3/images.lock.json).
Không có interface quản trị qua bridge; quản trị bằng docker exec.

```sh
timeout 120s python3 scripts/lab.py inspect
sudo timeout 360s python3 scripts/lab.py reset
sudo timeout 150s python3 scripts/lab.py destroy
```

Lệnh sudo cần chạy trong terminal nếu yêu cầu mật khẩu. Script chỉ thao tác
lab a1-triangle3, giữ nguyên source input/oracle/reference; bằng chứng trong
runs/lab-setup-20261110/ và runs/triangle3/evidence/. Không cài Ollama/Batfish.

## Kiểm chứng reference — syntax + lab

Đã hiện thực `src/a1_intent_routing/verifiers.py` và runner
`scripts/verify_dev.py`. Checker dùng parser FRR 10.7.1 và nạp thử trong
container tách biệt với mgmtd/zebra/staticd/ospfd; chỉ áp cả bộ router lên lab
sau khi checker pass. Lab tester reset sạch, giữ evidence ping/traceroute dữ
liệu, kernel FIB, FRR RIB, OSPF neighbor/interface và reset isolation.

Xem [phạm vi, giới hạn và lệnh tái lập](../../docs/phases/03-verification.md),
[tiến độ/kết quả thực tế](../../docs/progress.md). ECMP multipath và chứng minh
negative reachability chưa được hỗ trợ đầy đủ, trả environment_error; không
lấy một lần ping/trace làm pass all_paths. Coverage hiện chỉ syntax + lab,
chưa có Batfish. Pilot one-pass được ghi riêng bên dưới; chưa có vòng tự sửa.

```sh
timeout 180s python3 scripts/verify_dev.py syntax --case dev_static_01
sudo timeout 1200s python3 scripts/verify_dev.py suite
# RUN là thư mục suite thật, có suite.json:
timeout 30s env A1_LIVE_SUITE=runs/verifiers/RUN PYTHONPATH=src python3 -m unittest discover -s tests/integration -v
```

`runs/verifiers/` giữ cả configs lỗi, command logs và report có
`device/property/expected/observed/evidence`. Unit tests và integration audit
được tách riêng; trạng thái xác minh từng reference xem reference_configs/README.md.

## Ollama one-pass pilot — 2026-11-10

Dùng đúng một model `qwen3:4b-instruct-2507-q4_K_M`, digest
`0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`,
Q4_K_M/Apache-2.0, Ollama 0.40.16 local-only. Context 4096, output 2048,
temperature 0, seed 539, think=false; [cấu hình pin](../../configs/one-pass-pilot.json).
Quan sát thật: 14%/86% CPU/GPU, 31/37 layers GPU; peak 2723 MiB trên RTX 2050
4 GiB. Không kết luận full GPU từ size weights; đây chỉ là lựa chọn pilot.

| Dev pilot | Kết quả |
| --- | --- |
| static | fail: syntax đạt, next hop sai làm lab reachability/path thất bại |
| OSPF | fail: FRR từ chối wildcard-mask syntax; không áp lên lab |
| path+regression | pass các check syntax + lab hiện có |

Static smoke riêng cũng fail; tổng bốn lần sinh được yêu cầu, mỗi lượt đúng một
request, repair_count=0. Không oracle/solution trong prompt, không retry để cứu
baseline, không đổi prompt theo đáp án. Token/durations/raw response và lỗi được
giữ trong runs/one-pass/20261110T150148-657370+0700/; xem
[summary nhỏ](../../results/one-pass-pilot.json) và [runbook](../../docs/phases/04-one-pass-pilot.md).
Đây không là số liệu evaluation chính thức; chưa chạy eval hoặc vòng sửa.

```sh
timeout 30s python3 scripts/ollama_local.py start
timeout 20s python3 scripts/ollama_local.py status
sudo timeout 2400s python3 scripts/one_pass_pilot.py sequence
```

30 tests offline và 3 pilot artifact audits đạt. Lab đã được khôi phục static
base; các quan sát runtime là tại mốc ghi nhận. Không cài lại driver/CUDA toolkit,
không mở API ra mạng công cộng. Lệnh cài/pull model có kiểm checksum/digest trong
runbook; không tự tải model khác hoặc chạy lại chỉ để lấy kết quả đẹp hơn.
