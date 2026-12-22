# Bằng chứng lịch sử trước mở rộng

Tài liệu giữ chi tiết kỹ thuật và kết quả đã quan sát trước giai đoạn SyNET/Batfish.
Không dùng mô tả dependency cũ để suy trạng thái hiện tại.

# Tiến độ triển khai

## Trạng thái hiện tại — Ollama one-pass pilot, 2026-11-10

Đã cài Ollama cục bộ, tải đúng một model và chạy static smoke + một lượt pilot
cho mỗi dev đã kiểm reference. Không có vòng sửa, không đổi prompt theo kết quả,
không chạy eval và không coi các lượt này là số liệu đánh giá chính thức.

### Runtime/model thực dùng

- GPU đo trước cài: RTX 2050, VRAM 4096 MiB, dùng 15 MiB, driver 580.178.04.
  RAM available 15,690,686,464 byte, disk còn 292G tại mốc đo ban đầu; snapshot
  lưu lúc 14:45:18 ghi RAM available 16,012,836,864 byte. Không cài lại
  driver/CUDA toolkit/Docker; chỉ dùng runtime libraries kèm package Ollama.
- Ollama 0.40.16 official Linux amd64, archive SHA-256
  87bfafb2acbc89b2e6a1be0a9043de6aa75fb450696f86bc426e65fc448f788d;
  cài runs/tools/ollama-0.40.16, service dưới tài khoản người dùng, chỉ nghe
  127.0.0.1:11434, cloud inference tắt. Không đổi systemd/global config.
- qwen3:4b-instruct-2507-q4_K_M; digest
  0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0;
  Q4_K_M, Apache-2.0; registry 4.02B, API 4.0B, API size 2,497,293,803 byte.
  Tag/size/license/quantization/context được tra nguồn chính thức trước tải;
  API show/tags sau tải đối chiếu digest/Q4_K_M, maximum context 262144.
- Context pilot 4096, max output 2048, temperature 0, seed 539, top_k 40,
  top_p 0.9, repeat_penalty 1.0, think=false; JSON schema, generation timeout
  300s. Cấu hình đầy đủ ở configs/one-pass-pilot.json; không tự tải model khác.
- KV F16 4096 ước tính 576 MiB ngoài weights/compute/runtime. Quan sát thật
  từng response: CLI 14%/86% CPU/GPU, log offloaded 31/37 layers to GPU;
  API size 3,172,865,145 byte, size_vram 2,727,346,175 byte, context_length 4096.
  nvidia-smi trong request: peak memory used 2723 MiB. Đây là partial CPU/GPU
  offload, không phải kết luận weights vừa toàn bộ GPU. Đây là lựa chọn pilot,
  chưa có so sánh để gọi là model tốt nhất.

### Code và ranh giới one-pass

- ollama_client.py dùng HTTP loopback, tắt proxy/redirect ra ngoài, không retry
  generation; raw bytes và API metrics được lưu. one_pass.py chỉ đọc input,
  topology, base/, builder không nhận oracle/solution/feedback. Comments về
  provenance của base không đưa vào prompt; route nền thật vẫn có.
- one_pass_pilot.py reset lab sạch trước mỗi lượt; mỗi lượt chỉ một api/chat,
  repair_count/attempt_index=0. Evaluator đọc oracle sau generation, kiểm syntax
  rồi mới reset/apply candidate sạch để chấm. Không phản hồi lỗi cho model.
- Không thực thi shell/exec/do từ model. Config policy là ranh giới thực thi,
  không là syntax proof; FRR parser/isolated daemons vẫn là checker thật.
- Parse/cut/policy/syntax lỗi giữ raw/config/evidence, không gọi lần hai để cứu
  baseline. Thiếu metric dùng null + reason; không giả token=0.

### Kết quả thật — không là thống kê đánh giá cuối kỳ

Run: runs/one-pass/20261110T150148-657370+0700/. Mỗi hàng gọi sinh đúng một lần;
smoke và static pilot là hai lượt được yêu cầu độc lập, không là repair.

| Lượt | Kết quả | Syntax/lab | Input/output token API | HTTP wall / API total / tool / total (s) |
| --- | --- | --- | --- | --- |
| static smoke | fail | pass / fail | 1220 / 476 | 67.195 / 67.195 / 49.056 / 116.270 |
| static pilot | fail | pass / fail | 1220 / 476 | 17.918 / 17.918 / 48.926 / 66.862 |
| OSPF pilot | fail | fail / không chạy lab | 1344 / 612 | 24.382 / 24.381 / 15.843 / 40.243 |
| path+regression pilot | pass | pass / pass | 1464 / 475 | 19.369 / 19.368 / 39.929 / 59.317 |

Giá trị đầy đủ không làm tròn nằm trong record.json và results/one-pass-pilot.json.
Client HTTP wall khác API total_duration; load/prompt_eval/eval durations được giữ
riêng, không cộng trùng với latency. Smoke cold load API 28.625s, static pilot
warm load 0.000534s; cache/warm state được giữ, không gộp làm so sánh tốc độ chính thức.

- Static dùng next hop 10.0.23.1 ở R1 cho LAN H2, không kề R1 và không có route
  resolve được; ping H1/H2 thất bại, trace giữ ICMP unreachable/timeout thật.
- OSPF sinh network với wildcard mask kiểu IOS; FRR báo Unknown command ở cả
  ba router. Bộ config bị chặn trước apply, lab_status=null kèm reason not-run.
- Path+regression đạt ping/path hai chiều và giữ H3/H2 theo oracle hiện có.
- Cả bốn HTTP response done=true, done_reason=stop; không có output cut/JSON parse
  failure trong run thật này. Các nhánh đó được unit-test, không gọi lại model.

### Bằng chứng, kiểm tra và lỗi giữ lại

Raw response, request, generated-configs, evaluator reports, token/durations,
model show/tags, GPU samples và loaded-model/CLI ps snapshots nằm trong từng lượt.
Tổng bốn generation calls; audit request khớp builder chỉ có public inputs.
Model/prompt/options giữ nguyên trong sequence, không thay theo đáp án.

- 30 unit/contract tests đạt (0.098s), gồm prompt whitelist, duplicate/truncated
  JSON, shell policy, one-call/no-retry, metrics và exit codes.
- 3 pilot artifact audits đạt (0.008s), đọc raw HTTP/evaluator thật, tách tests
  offline và audit reference integration của giai đoạn trước.
- Registry từng trả HTTP 503 sau download weights trong pull-model.log; retry
  cùng tag dùng cache thành công, log retry tách file. Đây là retry tải model,
  không phải retry generation; chưa có chat trước sequence.
- Suite khôi phục static base tại
  runs/triangle3/evidence/20261110T150631-367518+0700-one-pass-final-restore/.
  Inspect độc lập lúc 15:11:16 pass tại
  runs/triangle3/evidence/20261110T151116-406591+0700-inspect/.
  Không xóa config/model output thất bại. Không commit/push.

Lệnh tái lập và nguồn chính thức: docs/phases/04-one-pass-pilot.md. Lệnh pilot đã
được người dùng chạy trong terminal do reset veth/netns cần sudo:

```sh
sudo timeout 2400s python3 scripts/one_pass_pilot.py sequence
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 30s env A1_PILOT_RUN=runs/one-pass/20261110T150148-657370+0700 PYTHONPATH=src python3 -m unittest discover -s tests/integration -p test_one_pass_evidence.py -v
```

### Coverage, blocker và bước tiếp theo

Hạ tầng Ollama/client/lab hoạt động tại mốc ghi nhận; không có blocker ngăn ba
pilot chạy. Các fail là output/config model được giữ thật. Evaluator hiện chỉ
syntax + lab; Batfish chưa có, ECMP exhaustive/negative reachability còn unsupported.
Lab được reset sạch sau sequence; service loopback vẫn là process cục bộ, model
có thể unload theo keep_alive 5m. Không suy trạng thái hiện tại từ snapshot quá khứ.

Khi được giao: khóa giao thức warm/cold/cache trước đánh giá, mở rộng coverage và
thiết kế feedback/repair riêng. Chưa triển khai vòng sửa hoặc tự đổi prompt để
làm đẹp kết quả; chưa có thống kê CI hoặc kết luận hiệu quả cuối kỳ.

---

## Lịch sử kiểm chứng syntax + lab — 2026-11-10

Đã hiện thực syntax_checker/lab_ping_tester pilot cho lab triangle3 và kiểm chứng
cả ba dev reference bằng FRR 10.7.1 đã pin. Suite cuối
`runs/verifiers/20261110T142207-982267+0700/` kết thúc với 9/9 assertion đúng;
đây là assertion của kiểm chứng/lỗi gieo, không là số liệu baseline/agent LLM.
Chưa có Batfish, model hoặc vòng tự sửa. ECMP exhaustive coverage còn unsupported.

### Thay đổi

- `src/a1_intent_routing/verifiers.py`: structured findings và reports với
  device/property/expected/observed/evidence; status pass/fail/environment_error,
  coverage/unsupported và thời gian. Mất evidence/tool/timeout không thành pass.
- Syntax kiểm đủ ba router: integrated parser FRR thật và nạp thử vào
  mgmtd/zebra/staticd/ospfd trong container tách biệt network none; cleanup riêng
  container kiểm thử. Đối chiếu help/source chính thức của đúng tag 10.7.1.
- `scripts/verify_dev.py`: freeze candidate, syntax gate, reset/apply lab sạch,
  kiểm isolation, hội tụ và oracle. Router IP phải do FRR candidate đặt; không
  dùng lệnh bootstrap cấp IP để che lỗi cấu hình. Không có bridge quản trị.
- Hoàn thiện `reference_configs/dev_ospf_01/{base,solution}/`. Giữ nguyên oracle,
  input và topology. Các bộ đã kiểm có marker syntax+lab theo scope; Batfish
  vẫn UNVERIFIED. `reference_configs/verification.json` giữ hash snapshot thực
  đã kiểm; sau kiểm chỉ đổi comment nhãn, không đổi dòng lệnh.
- Tests parser/status/timeout và fixture OSPF JSON ghi từ lab thật; integration
  audit ở tests/integration, tách khỏi 24 tests offline. Summary nhỏ có thể
  theo dõi Git: `results/dev-verification.json`; raw runs vẫn Git ignore.
- Hướng dẫn chi tiết và lệnh: `docs/phases/03-verification.md`.

### Kết quả thực tế của suite cuối

| Ca/lỗi gieo | Kết quả | Bằng chứng/phạm vi |
| --- | --- | --- |
| dev_static_01 reference | pass | syntax toàn bộ; ping và traceroute H1↔H2 |
| dev_ospf_01 reference | pass | syntax; neighbor Full, interface area/cost/passive, RIB protocol/next hop; ping/trace hai chiều |
| path base regression-only | pass | H3↔H2 trước thay đổi; không gọi là full intent pass |
| dev_path_regression_01 reference | pass | H1↔H2 theo path và giữ H3↔H2 |
| syntax fault | fail, đúng kỳ vọng | FRR báo Unknown command; không áp lên lab |
| missing return route | fail, đúng kỳ vọng | ping không có phản hồi và path không đạt |
| wrong path | fail, đúng kỳ vọng | ping vẫn đạt; trace H1–R1–R3–R2–H2 vi phạm path |
| broken regression | fail, đúng kỳ vọng | intent H1/H2 vẫn đạt, H3/H2 thất bại |
| ECMP fault | environment_error, đúng kỳ vọng | kernel FIB multipath; unsupported exhaustive all_paths/any_path, không cho pass giả |

Mỗi candidate được áp đều có reset-isolation.json: sáu ID container mới, tài
nguyên ngoài lab/network IDs/route host không đổi, hash source trước/sau khớp.
Lỗi gieo nằm trong runs/; không sửa oracle hoặc source answer để làm đạt.

Người dùng chạy suite trong terminal bằng sudo để tạo/xóa veth/netns; agent
không đọc/lưu mật khẩu hoặc thay bước cấp quyền. Suite cuối khôi phục static
base lúc 14:26; inspect độc lập lúc 14:27:39 tiếp tục pass. Bằng chứng reset:
`runs/triangle3/evidence/20261110T142611-886937+0700-post-verification-reset/`;
inspect: `runs/triangle3/evidence/20261110T142739-063538+0700-inspect/`.

Lệnh kiểm tra đã chạy:

```sh
sudo timeout 1200s python3 scripts/verify_dev.py suite
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 30s env A1_LIVE_SUITE=runs/verifiers/20261110T142207-982267+0700 PYTHONPATH=src python3 -m unittest discover -s tests/integration -v
timeout 120s python3 scripts/lab.py inspect
timeout 10s env PYTHONPATH=src python3 -m a1_intent_routing check-inputs data/dev --oracle-dir data/oracles/dev
timeout 10s git diff --check
```

24 tests offline đạt (0.058s); 3 integration artifact audits đạt (0.002s), dùng
stdout/command/isolation thực của suite nêu trên, không dùng fixture thay lab.
Ba input/oracle vẫn nạp hợp lệ. Log tests ở runs/verifier-probes/.

### Lỗi được giữ và sửa

- Probe `20261110T135407-965182+0700`: thiếu vtysh.conf trong môi trường dry-run,
  FRR exit 0 vẫn có diagnostic. Đây là lỗi setup checker; không là kết luận
  reference sai. Đã cung cấp đúng config path và vtysh.conf, phân loại thiếu
  dependency/config kiểm thử là environment_error trong bản hiện tại.
- Suite `20261110T140040-468301+0700`: parser coi note idempotent mgmtd là lỗi.
- Suite `20261110T140258-814250+0700`: parser OSPF đọc sai shape neighbors/nbrState,
  mặc dù raw FRR đã Full; đã sửa bằng fixture có provenance và test parser.
- Suite `20261110T141333-713523+0700`: snapshot RIB trước khi route OSPF cài xong;
  ping đầu lỗi trong khi traceroute sau đó tới đích. Đã chờ đủ route yêu cầu và
  FIB ổn định với timeout 60s, thêm test Full không đồng nghĩa route sẵn sàng.
- Các suite trên và mọi config/command lỗi được giữ nguyên, không ghi đè kết quả.

### Giới hạn và bước tiếp theo

Coverage hiện chỉ syntax + lab cho static/OSPF pilot, không là mọi daemon FRR.
ECMP multipath và chứng minh negative reachability chưa được bao phủ đầy đủ;
unsupported trả environment_error. Traceroute thiếu/không rõ trong khi ping đạt
không được coi path pass. Base OSPF và full intent của các bộ nền chưa kiểm riêng
vẫn có trạng thái giới hạn/UNVERIFIED như bảng reference.

Bước tiếp khi được giao: mở rộng ECMP data-plane coverage, Batfish FRR
compatibility và giữ bất đồng lab/Batfish; sau đó mới model/one-pass/vòng sửa.
Không commit/push; giữ mọi chỉnh sửa có trước yêu cầu này. Trạng thái lab được
ghi tại thời điểm kiểm, cần inspect lại ở lần sử dụng tiếp theo.

---

## Lịch sử triển khai hạ tầng lab — 2026-11-10

Foundation đã hoàn thành; hạ tầng lab thật đã được deploy và reset, kiểm độc lập
sau reset lúc 13:43 (+07:00) đạt. Lab `a1-triangle3` đang chạy sáu container từ
static base sạch, không áp solution. Chưa có model/agent, Ollama, Batfish hoặc
kết quả chấm intent; oracle/reference solutions vẫn UNVERIFIED. Đây là trạng thái
quan sát tại mốc ghi nhận, không bảo đảm lab/môi trường còn giống ở lần đọc sau.

### Đã triển khai

- `labs/triangle3/triangle3.clab.yml`: đúng graph/IP/interface của topology nguồn;
  mọi node network-mode none, bỏ bridge quản trị và external-access. Quản trị
  bằng docker exec; eth0 host là dữ liệu, router dùng eth1/2/3.
- `labs/triangle3/images.lock.json`: Containerlab 0.83.0 commit fb20edd45, SHA-256
  archive/binary; FRR tag 10.7.1 và Alpine tag 3.24.4 kèm registry digest và image ID.
  Nguồn chính thức và quyết định triển khai ở `labs/triangle3/README.md`.
- `scripts/install_containerlab.py`: cài binary chính thức cục bộ trong runs/tools,
  kiểm checksum; không dùng setup all, không cài lại Docker hoặc bật SUID.
- `scripts/lab.py`: prepare/deploy/inspect/reset/destroy đúng lab, chống đụng tên
  không thuộc dự án, command timeout, log thật và hash source trước/sau.
- `labs/triangle3/frr/daemons`, startup router/host: bản sao runtime từ static base;
  bật zebra/staticd/mgmtd/watchfrr, tắt OSPF/BGP, forwarding router=1/host=0.
  Cấu hình gốc không được bind vào container; không ghi đè input/oracle/solution.
- `tests/test_lab.py`: hai contract tests cho graph/interface/image pin và chặn
  container trùng tên/ngoài lab. README và environment cập nhật theo bằng chứng.

### Môi trường và quyền thực tế

Tái kiểm khoảng 13:30–13:31 (+07:00): Docker client/server 29.1.3 dùng được;
RAM available 15,830,138,880 byte, disk còn 292G. Có sáu container dự án khác đã
exited; giữ nguyên. Containerlab thiếu trong PATH lúc kiểm, sau đó đã cài binary
0.83.0 vào runs/tools (không cài global). `sudo -n true` báo cần mật khẩu.
Người dùng tự chạy lệnh sudo trong terminal cho deploy/reset; agent không đọc,
lưu mật khẩu hoặc dùng privileged helper để thay việc cấp quyền.

### Kiểm tra và bằng chứng thật

Các lệnh đã chạy (deploy/reset do người dùng thực thi trong terminal):

```sh
timeout 90s python3 scripts/lab.py prepare
sudo timeout 240s python3 scripts/lab.py deploy
timeout 120s python3 scripts/lab.py inspect
sudo timeout 360s python3 scripts/lab.py reset
timeout 120s python3 scripts/lab.py inspect
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 10s env PYTHONPATH=src python3 -m a1_intent_routing check-inputs data/dev --oracle-dir data/oracles/dev
timeout 10s git diff --check
```

- Prepare: FRR vtysh -C dry-run trên ba bản sao static base đạt, trước khi áp lên
  lab. Không phải full syntax_checker hoặc kiểm cú pháp của solution/OSPF.
- Deploy lúc 13:38:16: sáu container running, đúng IP/interface/up, host gateway,
  forwarding và FRR/vtysh 10.7.1_git. Watchfrr, mgmtd, zebra, staticd đều chạy.
- Sáu link × hai chiều = 12 probe ping trực tiếp qua interface dữ liệu đạt
  (mỗi probe hai echo). Không dùng ping này để suy đường đi/intent từ host xa.
- Reset lúc 13:42:16: Containerlab destroy exit 0 xóa đúng sáu node; deploy lại
  và smoke đạt. Kiểm độc lập lúc 13:43:31 tiếp tục đạt. Đã đối chiếu sáu ID lab
  mới không trùng ID trước reset; sáu container dự án khác giữ ID/state/status,
  Docker networks và bảng route host không đổi so với trước deploy.
- Hash topology/input/oracle/reference trước/sau deploy/reset/inspect khớp.
- 16/16 unit/contract tests đạt (0.035s); ba input/oracle hợp lệ; diff whitespace
  check đạt. Phân biệt tests offline này với smoke lab thật nêu trên.

Bằng chứng local, bị Git ignore:

- `runs/lab-setup-20261110/`: inventory, sudo error, release metadata/checksum,
  pull logs, image inspect, kiểm isolation sau reset và final-checks.json.
- `runs/triangle3/evidence/20261110T133635-867975+0700-prepare/`.
- `runs/triangle3/evidence/20261110T133816-983615+0700-deploy/`.
- `runs/triangle3/evidence/20261110T133915-842962+0700-inspect/`.
- `runs/triangle3/evidence/20261110T134029-352181+0700-inspect/`.
- `runs/triangle3/evidence/20261110T134216-560995+0700-reset/`.
- `runs/triangle3/evidence/20261110T134331-972687+0700-inspect/`.

Giữ cả inspect lỗi trước deploy tại
`runs/triangle3/evidence/20261110T133736-662146+0700-inspect/`: environment_error
vì chưa có container, không phải pass. Image probe cho thấy ip BusyBox không hỗ
trợ -j; inspector dùng dạng text -o. Log Containerlab có INFO không disable được
TX checksum offload của eth0 router vì router không có eth0 khi network-mode none;
không sửa interface host hoặc che log này. Containerlab tạo/xóa file SSH riêng lab
`/etc/ssh/ssh_config.d/clab-a1-triangle3.conf` trong lifecycle, không dùng để probe.

Không cài lại Docker, không cài FRR trực tiếp lên host, không thay driver/firewall
hoặc mạng vật lý; không cài Ollama/Batfish, không commit/push. Các chỉnh sửa tài
liệu có sẵn từ yêu cầu trước được giữ.

### Bước tiếp theo

Khi được giao: xác minh oracle bằng config đúng/lỗi gieo, bổ sung reference OSPF,
pilot syntax_checker/lab_ping_tester và Batfish compatibility theo coverage.
Chưa tự áp solution/model output trong bước hạ tầng này. Dùng runbook lab để
inspect/reset/destroy; reset cần terminal sudo nếu yêu cầu mật khẩu. Quyền sudo
trong terminal không được giả định chia sẻ với phiên công cụ của agent.

---

## Lịch sử cập nhật tài liệu sau foundation — 2026-11-10

Foundation đã hoàn thành. Chưa triển khai lab/model/verifier; bước triển khai
kế tiếp là chuẩn bị/pin công cụ và lab, trong phạm vi người dùng giao. Các phần
lịch sử bên dưới giữ nguyên ngày đo, số liệu và kết quả; cần tái kiểm môi trường
trước tác vụ phụ thuộc vào trạng thái hiện tại.

Lần chỉnh tài liệu này đã:

- Chuyển tài liệu foundation vào `docs/phases/01-foundation.md` và tập trung
  tiến độ tại `docs/progress.md`; cập nhật mọi tham chiếu tới hai đường dẫn.
- Tổ chức hướng dẫn theo giai đoạn/chức năng, bỏ lịch sinh hoạt và giới hạn
  thời lượng giai đoạn; giữ timeout kỹ thuật, timestamp và kết quả quan sát.
- Giới hạn quy định không cài công cụ trong AGENTS/prompts vào foundation đã
  hoàn thành; giai đoạn sau theo phạm vi người dùng giao và quyền hiện hành.
- Thêm quy ước văn phong kỹ thuật lâu dài; START-HERE dùng remote SSH
  `git@github.com:hoangdonguit/a1-intent-routing-agent.git` trong hướng dẫn.
  Không đổi remote Git thực tế hoặc chạy các lệnh commit/push trong tài liệu.
- Không sửa logic Python, dữ liệu benchmark/config hoặc nội dung references/.

Kiểm tra lúc khoảng 13:27 (+07:00), 2026-11-10:

```sh
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 10s env PYTHONPATH=src python3 -m a1_intent_routing check-inputs data/dev --oracle-dir data/oracles/dev
timeout 10s git diff --check
```

14/14 tests đạt (0.034s); ba input/oracle hợp lệ, CLI exit 0; whitespace check
đạt. Đã rà Markdown ngoài references/ theo ngữ cảnh: giữ chiều traffic, tên slide
và checkpoint buổi 9 của môn học. Đã kiểm 16 file Markdown và 14 liên kết tương đối: không có đích thiếu;
hai đường dẫn mới tồn tại, không còn tham chiếu tới đường dẫn cũ. Không chạy lại preflight trong lần chỉnh
tài liệu này, vì vậy không có quan sát môi trường mới. Không commit/push.

## Lịch sử hoàn thành foundation — chặng 04

Ngày 2026-11-10, chặng 04 bắt đầu khoảng 13:11 (+07:00); kiểm tra thực tế
lúc 13:11:49; kiểm cuối lúc 13:13:27, kết thúc khoảng 13:14. Đây là mốc hoàn thành
foundation; chưa triển khai backlog giai đoạn tiếp theo. Lịch sử các chặng
được giữ bên dưới. Các quan sát môi trường và kết quả kiểm tra trong phần này
thuộc ngày ghi nhận, không xác nhận trạng thái môi trường hiện tại.

## Sản phẩm foundation tại mốc chặng 04

- `src/a1_intent_routing/{contracts.py,__main__.py,__init__.py}`, pyproject.toml:
  dataclass/parser, CLI kiểm input/oracle, trạng thái và bản ghi vòng chạy.
- `topologies/triangle3.json`: ba router tam giác, ba host, IP/link/gateway rõ.
- `data/dev/`: đúng ba input static, OSPF, path_regression; `data/oracles/dev/`:
  oracle độc lập, traffic hai chiều/path và OSPF RIB/area/next hop.
- `reference_configs/dev_{static,path_regression}_01/{base,solution}/`:
  cấu hình thủ công R1/R2/R3, phân biệt nền/đáp án, tất cả UNVERIFIED.
- `tests/test_contracts.py`, `tests/test_dev_cases.py`: 14 unit/contract tests;
  `scripts/preflight.py`: đọc dependency/phần cứng với timeout từng probe.
- README, architecture, requirements, environment, source-review và các README
  dữ liệu/reference mô tả phạm vi và giới hạn. Chặng 04 chỉ cập nhật README,
  handoff và ghi nhận preflight mới trong environment; không mở rộng tính năng.

## Lệnh đã chạy và kết quả

Tại lần kiểm tra trên, từ root repo với Python 3.12.3; không cài dependency:

```sh
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 10s env PYTHONPATH=src python3 -m a1_intent_routing check-inputs data/dev --oracle-dir data/oracles/dev
timeout 55s python3 scripts/preflight.py
timeout 10s git diff --check
timeout 10s git diff --stat
timeout 10s git diff -- README.md
timeout 10s git status --short
timeout 10s git ls-files
timeout 10s git ls-files --others --exclude-standard
timeout 10s git check-ignore references/assignment.txt models/probe.gguf runs/probe.json .env
```

- 14 tests đạt (0.035s), exit 0; fixtures và validation dữ liệu offline,
  không là smoke test verifier hoặc lab. Tests môi trường không cho pass giả.
- Ba input và oracle nạp thành công, exit 0. CLI thực tế dùng input paths và
  `--oracle-dir`; topology lấy tương đối từ input. Không dùng hai option
  `--topology`/`--cases` của ví dụ prompt 04 vì CLI hiện không hỗ trợ chúng.
- Preflight exit 0, không timeout; exit 0 chỉ nghĩa script hoàn tất báo cáo.
  CPU i5-11400H, 6 core/12 thread; RAM 24,903,290,880 byte, available khoảng
  16.93 GB tại thời điểm đo; disk /home còn 293G; RTX 2050 4096 MiB,
  driver 580.178.04. Docker client/server 29.1.3 available.
- Containerlab, Ollama CLI, vtysh: missing trong PATH. Ollama service:
  unavailable, curl exit 7, không kết nối 127.0.0.1:11434.
- Git diff whitespace check đạt. Rà cả source/data/reference mới vì các file
  này còn untracked, không xuất hiện trong git diff mặc định.
- Git status vẫn có README modified và các thư mục/file triển khai untracked;
  chưa stage/commit/push. `git ls-files` không có references/models/raw runs
  hoặc file secrets; các đường dẫn kiểm ignore đều bị bỏ qua. Không sửa Git
  identity/global config. Không in giá trị bí mật ra báo cáo.

Kiểm cuối bằng script Python có timeout 10s trên file tracked và untracked
không bị ignore: không phát hiện trailing whitespace hoặc các mẫu private key,
AWS access key, GitHub/OpenAI token đã kiểm. Đây là rà mẫu giới hạn, không là
chứng nhận không có mọi loại secret. `git diff --check` và status đã tái kiểm
sau khi cập nhật tài liệu; không có lỗi whitespace.

## Giới hạn và blocker ghi nhận tại chặng 04

Chưa có model payload builder, orchestrator, ba verifier hoặc inference.
Chưa xác minh FRR syntax, Batfish service/API/coverage, image FRR, quyền tạo
container/network và lab connectivity. Docker available không chứng minh các
mục này hoạt động. Cấu hình tham chiếu static/path+regression còn UNVERIFIED;
base/solution OSPF pending. Oracle chưa được kiểm bằng cấu hình đúng và lỗi gieo.
Không gọi cấu hình thủ công là kết quả baseline LLM one-pass.

Schema kiểm quan hệ dữ liệu, không chứng minh routing/OSPF hội tụ. Dataclass
chỉ có invariant tối thiểu; coverage và artifact phải được verifier kiểm thật.
Chưa có test payload end-to-end; khi có builder phải kiểm oracle/solution không
lọt vào model. Còn 5 dev + 24 eval để đủ 8/24 và cân bằng bốn nhóm; chưa tạo eval.

## Bước triển khai tiếp theo — chỉ kế hoạch

1. Dựa preflight, chuẩn bị Docker/Containerlab/FRR, pin phiên bản và lab tam giác;
   xử lý quyền/cài đặt theo ủy quyền riêng. Chưa tải image/model hoặc deploy.
2. Hoàn thiện reference OSPF; xác minh oracle bằng config đúng và lỗi gieo.
   Kiểm regression trước/sau thay đổi, reset lab sạch, hội tụ và timeout.
3. Pilot syntax_checker, lab_ping_tester và Batfish FRR compatibility; ghi coverage,
   unsupported và bất đồng. Cân tài nguyên RAM/VRAM trước Batfish cùng Ollama.
4. Pilot model 4B lượng tử hóa theo VRAM thực 4 GiB; pin tag/context/settings,
   thử vài cặp intent Việt–Anh trên dev. Codex viết code không là model thực nghiệm.
5. Chạy one-pass đầu tiên với token/thời gian/log thật; sau đó hai quỹ đạo sửa
   pass/fail và structured-error độc lập, tối đa 5 sửa sau lần sinh đầu.
6. Hoàn thiện 8 dev/24 eval và topology 6 router/eBGP/prefix theo proposal;
   giữ eval ngoài chỉnh prompt. Thống kê ghép cặp/bootstrap CI khi đủ dữ liệu.

---

# Lịch sử chặng 02 — foundation chưa hoàn thành tại mốc này

2026-11-10, khoảng 09:14–09:23 (+07:00), ghi nhận chặng 02.
Người dùng chỉ giao chặng 02 rồi dừng; không thực hiện prompt 03 hoặc 04.
Các thay đổi chặng 01 được giữ nguyên, README được cập nhật trạng thái mới.

## Đã có

- pyproject.toml, package src/a1_intent_routing chạy bằng PYTHONPATH=src.
- Dataclass/parser topology, CaseInput, CaseOracle tách biệt, NetworkCheck,
  StructuredError, ToolResult và RunRecord. Chính sách chiều đi/về, ECMP,
  repair_count 0..5, null cho đo lường chưa có được ghi trong architecture.md.
- CLI check-inputs kiểm dữ liệu và quan hệ topology, lỗi có file/field và exit 1;
  tập input rỗng không được coi hợp lệ. Oracle chỉ nạp bằng option evaluator.
- scripts/preflight.py chỉ đọc, subprocess argv list, timeout mỗi probe,
  báo dependency thiếu/unavailable, không cài đặt hoặc khởi chạy dịch vụ/lab.
- Các thư mục data/dev, topologies, reference_configs có README nêu trạng thái
  pending, chưa chứa ba ca dev hay topology/reference configs chặng 03.

## Kiểm tra đã chạy

```sh
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 55s python3 scripts/preflight.py
timeout 5s env PYTHONPATH=src python3 -m a1_intent_routing check-inputs data/dev
timeout 5s git diff --check
```

9 unit/contract tests đạt, fixture hai node tạo tạm bởi tests. Kiểm dữ liệu đúng,
lỗi subnet/IP/interface/path, enums, ID trùng, tách oracle, lỗi môi trường,
repair limit và probe timeout/missing. Không phải kiểm chứng routing/lab.
Preflight thật lúc 09:19:59: CPU/RAM/disk/GPU và Docker available; Containerlab,
Ollama CLI, vtysh missing trong PATH; Ollama localhost:11434 unavailable (curl 7).
Batfish service/image/coverage chưa kiểm. Lệnh check-inputs data/dev exit 1 vì
chưa có *.input.json, đúng kỳ vọng. git diff --check không báo lỗi whitespace.
Không pip install, tải package/model/image, sudo, thay network host, commit/push.

## Pending ghi nhận sau chặng 02

Bắt đầu docs/phases/01-foundation.md: topology tam giác, đúng ba ca dev và oracle
riêng, reference configs UNVERIFIED. Cần bổ sung metadata gateway/OSPF/RIB có
kiểm tra khi ca yêu cầu; hợp đồng hiện chỉ kiểm link IPv4 và traffic/path.
Chưa có model payload builder, orchestrator, syntax checker, Batfish hay lab tester.
Dataclass chỉ bảo vệ invariant tối thiểu lúc khởi tạo; artifact path không chứng
minh bằng chứng thật. Verifier sau này phải kiểm coverage/bằng chứng bắt buộc,
ECMP và trạng thái cuối, không dựa riêng vào schema.

Blocker lab/model vẫn như docs/environment.md; không cần giải quyết chúng để
viết ca offline. Chỉ cài hệ thống hoặc chạy lab khi có ủy quyền mới phù hợp.

## Bàn giao sau chặng 03 — 2026-11-10

Chặng 03 đã hoàn thành; dừng trước chặng 04 theo yêu cầu mới. Phần bàn giao
chặng 02 phía trên là lịch sử, trạng thái tại mốc chặng 03 được ghi nhận tại đây.

- Có topologies/triangle3.json, sáu node/sáu link, gateway host được validation.
- Đúng ba input dev: static, OSPF, path_regression; ba oracle riêng tại
  data/oracles/dev. Mỗi chiều là check riêng; path all_paths cấm ECMP né đường
  yêu cầu. OSPF có property RIB protocol/next hop/area, chưa có adapter kiểm thật.
- Static và path_regression có base/solution thủ công, đủ ba router mỗi bộ.
  Base regression giữ H3↔H2; solution thêm H1↔H2. Tất cả UNVERIFIED.
- OSPF reference/base configs pending. Chưa có payload builder nên chưa test
  payload; chỉ kiểm hợp đồng tách input/oracle, không tuyên bố chống rò payload
  đã được kiểm chứng end-to-end.
- README, architecture và hướng dẫn dữ liệu/reference đã cập nhật. Các thay đổi
  sẵn có từ chặng trước được giữ; không commit/push.

Kiểm tra thực tế chặng 03:

```sh
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
timeout 5s env PYTHONPATH=src python3 -m a1_intent_routing check-inputs data/dev --oracle-dir data/oracles/dev
timeout 5s git diff --check
```

14 unit/contract tests đạt; ba input và oracle nạp được, CLI exit 0;
whitespace check đạt. Đây là validation dữ liệu offline, không chứng minh FRR
syntax, forwarding, OSPF hội tụ hoặc oracle đúng bằng lab.

Không tạo eval, chạy/giả LLM, deploy lab, tải dependency/model/image hay thay host.
Các blocker môi trường chặng trước chưa tái kiểm; không có bằng chứng mới về lab.
Khi được giao tiếp: chặng 04 theo prompt riêng; seeded broken configs và kiểm
oracle bằng lab thuộc giai đoạn kiểm chứng tiếp theo. Còn 5 dev + 24 eval, eBGP/prefix và topology
6 router trong backlog cuối kỳ, không bị loại khỏi phạm vi.
