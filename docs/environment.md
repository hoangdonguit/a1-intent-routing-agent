## Quan sát ngày16/11/2026

[Inventory mới](../results/dev-acceptance-20261116/environment.json) dùng lệnh
đọc cótimeout. Batfish banđầu stopped, đã start đúngcontainer đãpin vàkiểm
version/routes/initIssues thật. Ollama endpoint banđầu connection refused, đã
start binarylocal0.40.16vàxácnhậnmodeldigest4B. Khôngdownload/cài/globalconfig.
Các quan sát này chỉ cógiátrị tại thờiđiểm ghi nhận, không bảođảm service sau reboot.

## Quan sát phục vụ nghiệm thu 2026-11-14

[Inventory đọc có timeout](../results/acceptance-20261114/environment.json) ghi
thời điểm UTC/Python/CPU/RAM/GPU/Docker/Ollama thực tế; không cài dependency
hoặc thay host network. Missing vtysh host không thay kết quả syntax trong
image FRR pin. Lab calibration mới có12controls vàrestore2/2exit0; quan sát
đó không bảo đảm lab sẵn sàng ở thời điểm khác. Khảo sátVI–EN4B đã chạy8calls;
6–8B chưa khảo sát và là mở rộng theo PDF nộp. Các quan sát trước giữ bên dưới.

# Môi trường quan sát — chặng 01

## Ghi nhận khi rà soát dev — 2026-11-14

Lệnh đọc lúc **12:27:33 UTC+07**, evidence local
`runs/dev-remediation-20261114-01/environment.json`: Docker truy cập được,
triangle3 và Batfish đang chạy; Ollama loopback 0.40.16, Qwen pin đúng digest,
context thực 8192. RTX 2050 4096 MiB, đang dùng 2771 MiB; RAM tổng 23749 MiB,
available 12893 MiB tại lần đo. Không suy trạng thái máy sau đó từ snapshot này.

`sudo -n true` trả 1 với `sudo: a password is required`; syntax checker trong
container cô lập và Batfish query vẫn chạy bằng quyền hiện có. Lab lifecycle /
packet capture của evaluator giữ yêu cầu root, cần nhập mật khẩu tại Terminal.
Không cài đặt/tải model hoặc đổi host route/driver trong lượt rà soát này.
[Thay đổi và kiểm chứng dev](phases/dev-remediation-20261114.md).

## Lịch sử chặng 01

Ngày 2026-11-10, Asia/Ho_Chi_Minh (+07:00). Audit bắt đầu khoảng 09:10,
đo máy lúc 09:11:44; hoàn tất lúc 09:13 (+07:00). Chỉ chạy lệnh đọc, mỗi
probe có timeout 3–10 giây. Không cài đặt, tải model/image hay khởi chạy lab.

Các kết quả bên dưới là quan sát tại ngày/giờ ghi nhận, không xác nhận môi trường
hiện tại. Các blocker là đánh giá tại mốc quan sát; cần tái kiểm trước triển khai.

## Kết quả thực tế

| Thành phần | Quan sát |
| --- | --- |
| Repo | `/home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent`, nhánh main theo origin/main; HEAD `84e6fcc`; working tree sạch trước audit |
| OS | Ubuntu 24.04.5 LTS, x86_64; Docker báo kernel 7.0.0-42-generic |
| Python | python3 3.12.3 |
| CPU | Intel Core i5-11400H @ 2.70 GHz, 1 socket, 6 core, 12 thread |
| RAM | free -h: tổng 23 GiB, available khoảng 16 GiB tại thời điểm đo |
| Swap | 34 GiB, dùng 0 B tại thời điểm đo |
| Disk chứa repo | /dev/nvme1n1p2 tại /home: 469 G tổng, 153 G dùng, 293 G còn, 35% |
| GPU | NVIDIA GeForce RTX 2050, 4096 MiB VRAM; driver 580.178.04; nvidia-smi truy cập được |
| Docker | /usr/bin/docker, client và server 29.1.3, API 1.52; docker version đọc được daemon bằng tài khoản hiện tại |
| Containerlab | Không tìm thấy trong PATH; containerlab version báo No such file or directory |
| Ollama CLI | Không tìm thấy trong PATH; ollama --version báo No such file or directory |
| Ollama service | GET http://127.0.0.1:11434/api/version thất bại kết nối (curl exit 7); không xác minh endpoint khác |
| FRR / Batfish | Không tìm thấy vtysh hoặc batfish trong PATH; chưa kiểm package, image hay service, chưa kết luận toàn máy không có |

CPU/GPU quan sát phù hợp mô tả proposal; RAM 23 GiB là số hệ điều hành báo,
không suy từ khai báo 24 GB. Chưa đo hiệu năng model hoặc khả năng đồng thời
chạy lab; VRAM 4 GiB chưa chứng minh model 4B/6–8B chạy được.

## Lệnh đọc dùng để tái kiểm

Chạy tại repo; không cần in environment/auth hoặc danh sách model/container:

```sh
timeout 5s date -Is
timeout 5s git status --short --branch
timeout 5s git log -1 --format='%h %s'
timeout 5s python3 --version
timeout 5s lscpu
timeout 5s free -h
timeout 5s df -h .
timeout 5s cat /etc/os-release
timeout 5s bash -c 'for c in docker containerlab ollama nvidia-smi vtysh batfish; do command -v "$c" || true; done'
timeout 10s nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
timeout 10s docker version --format '{{json .}}'
timeout 5s containerlab version
timeout 5s ollama --version
timeout 5s curl --noproxy '*' --max-time 3 -sS http://127.0.0.1:11434/api/version
```

Các probe độc lập đã chạy; lỗi dependency ở trên là kết quả thật, không phải
pass. Lệnh sandbox đầu tiên thất bại `bwrap: loopback: Failed RTM_NEWADDR:
Operation not permitted`; sau khi được cấp quyền chạy ngoài sandbox, các lệnh
đọc máy thành công theo từng kết quả nêu trên. Không dùng sudo hoặc đổi hệ thống.

## Blocker và hướng xử lý

- Lab thật bị chặn bởi Containerlab chưa có trong PATH; FRR/Batfish và image
  chưa được xác minh. Bước tiếp theo khi được giao: kiểm phiên bản/coverage,
  đề xuất cài đặt riêng và xin quyền trước thay đổi hệ thống/tải image.
- Chạy model bị chặn bởi Ollama CLI thiếu và endpoint mặc định không truy cập
  được. Cần xác minh cách phục vụ model, chốt model/tag/context/settings và
  pilot bộ nhớ sau khi được ủy quyền; không tải model trong audit.
- Python standard library có sẵn cho công việc offline; chưa kiểm venv/pip
  hay dependency dự án, chưa chạy unit test, fixture smoke test hoặc lab test.
- Docker daemon truy cập được chỉ chứng minh API đọc hoạt động; chưa kiểm
  tạo container, network, quyền lab hoặc tương thích FRR/Batfish.

## Bàn giao giới hạn chặng 01

Đã đọc nguồn và tạo requirements/environment; không có baseline, agent,
schema, topology hay kết quả định tuyến thực nghiệm. Không thực hiện prompt
02–04 theo yêu cầu người dùng. Không commit/push. Hướng dẫn tái lập foundation nằm trong `phases/01-foundation.md`.

## Tái kiểm chặng 04 — 2026-11-10 13:11:49 (+07:00)

`timeout 55s python3 scripts/preflight.py` hoàn tất exit 0 với Python 3.12.3.
Docker client/server 29.1.3 available; RTX 2050 4096 MiB, driver 580.178.04;
RAM tổng 24,903,290,880 byte, available 16,933,900,288 byte; /home còn 293G.
Containerlab/Ollama CLI/vtysh missing trong PATH, Ollama service unavailable
(curl exit 7 tại localhost:11434). Batfish, FRR image/syntax, quyền tạo
container/network, model inference và lab connectivity chưa kiểm.
Không cài đặt, deploy hoặc thay cấu hình hệ thống trong lần tái kiểm.

## Giai đoạn lab — quan sát ngày 2026-11-10, 13:30–13:43 (+07:00)

Tái kiểm: Docker client/server 29.1.3/API 1.52, tài khoản UID 1000 thuộc docker;
Docker API và image pull hoạt động. RAM tổng 24,903,290,880 byte, available
15,830,138,880 byte; swap dùng 0; filesystem /home 469G, còn 292G tại lần đo.
Sáu container của dự án khác đều exited và không bị thao tác. Containerlab chưa
có trong PATH lúc kiểm; `sudo -n true` exit 1, stderr `sudo: a password is required`.

Đã tải binary chính thức Containerlab 0.83.0 (commit fb20edd45, build
2026-11-07T10:37:39Z), kiểm checksums.txt của release và cài trong
`runs/tools/containerlab-0.83.0/containerlab`; không thay Docker hoặc cài global.
Archive SHA-256: `1ee43b8fd5979d8baa205e267480d69177f7461b2d1bf512df144800c08cfe2c`.
Binary SHA-256: `780bf9fb99197a2f37f636777232e2a72ad386b0430dac1c26d253cbd844fd49`.

Image thực tế linux/amd64 đã pull:

| Vai trò | Tag | Registry digest |
| --- | --- | --- |
| Router | quay.io/frrouting/frr:10.7.1 | sha256:e995beaa50fdc9edb35eadcfefa29b7f062cc06f2b812613789b68fa541554d2 |
| Host | alpine:3.24.4 | sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf |

Nguồn chính thức, image ID và lệnh tái lập:
[runbook lab](../labs/triangle3/README.md),
[image lock](../labs/triangle3/images.lock.json).

Người dùng chạy sudo deploy/reset trong terminal, không trao mật khẩu cho agent.
Lab a1-triangle3 deploy đạt lúc 13:38 và reset đạt lúc 13:42. Kiểm độc lập sau
reset lúc 13:43 ghi nhận 6 container chạy, interface/IP/gateway/forwarding đúng,
FRR/vtysh 10.7.1_git cùng mgmtd/zebra/staticd/watchfrr hoạt động, 12 hướng ping
trực tiếp đạt. Không gắn mạng quản trị, không có route mặc định router; host có
default qua router LAN. Bảng quản trị Containerlab hiện N/A là đúng thiết kế.

Sáu ID container lab đã được thay mới qua reset; sáu container cũ ngoài lab,
Docker networks và route host so với trước deploy không đổi. Source topology,
input/oracle/reference hash trước/sau khớp. Containerlab tự quản lý file SSH
riêng lab và các veth/netns; không sửa firewall, driver hay kết nối vật lý.
Log INFO offload eth0 router được giữ vì router không có eth0; không là lỗi probe.
Inspect trước deploy bị environment_error do thiếu container; ip -j BusyBox không
hỗ trợ và đã dùng ip -o text trong script. Không xóa các bằng chứng lỗi này.

Bằng chứng: runs/lab-setup-20261110/ và runs/triangle3/evidence/ (Git ignore).
Đây là smoke hạ tầng thật, không chứng minh intent, path/regression hoặc oracle
đúng; chưa chạy remote-host solution, OSPF, model/Ollama hay Batfish. Lab đang
chạy ở mốc ghi nhận; cần inspect lại để biết trạng thái ở lần sử dụng tiếp theo.

## Kiểm chứng syntax + lab — 2026-11-10

Dùng nguyên FRR 10.7.1/image digest và Containerlab 0.83.0 đã pin, không đổi Docker,
NVIDIA driver/firewall/mạng vật lý, không cài Ollama/Batfish. Docker exec đọc
được kernel route JSON (iproute2 6.15.0 trong router), traceroute ICMP numeric
và ping của BusyBox trong host. Help thực vtysh/daemon và nguồn FRR tag 10.7.1
được lưu/đối chiếu tại runs/verifier-probes/.

Suite runs/verifiers/20261110T142207-982267+0700 xác nhận ba reference pass
syntax+lab; bốn lỗi gieo fail đúng thuộc tính; ECMP multipath environment_error
vì chưa có exhaustive data-plane coverage. Chưa có kiểm Batfish hoặc model.
Các lần setup/parser/hội tụ lỗi trước đó giữ nguyên log, mô tả trong progress.

Sau mỗi candidate đã áp: container IDs mới, các container ngoài lab/network IDs
và route host không đổi theo reset-isolation.json. Hash topology/input/oracle/
reference trước/sau khớp. Các bộ reference sau kiểm chỉ đổi comment trạng thái,
hash trước/sau comment được ghi riêng trong reference_configs/verification.json.

Suite khôi phục static base lúc 14:26; inspect độc lập lúc 14:27:39 (+07:00)
pass, evidence runs/triangle3/evidence/20261110T142739-063538+0700-inspect/.
Container syntax tạm đã dọn. Đây là quan sát tại mốc ghi nhận, không xác nhận
môi trường tương lai. Quyền sudo cho reset được người dùng thực thi trong terminal;
không đọc/lưu mật khẩu. Unit tests 24 và audit integration 3 đạt, tách riêng.

## Ollama/model pilot — quan sát 2026-11-10

Trước cài: nvidia-smi ghi RTX 2050, 4096 MiB, dùng 15 MiB, driver 580.178.04;
RAM tổng 24,903,290,880 byte, available 15,690,686,464 byte, swap dùng 0;
disk /home còn 292G. Ollama CLI thiếu/service localhost:11434 chưa kết nối;
sudo -n cần mật khẩu. Đây là quan sát ban đầu; lần lưu preflight lúc 14:45:18 (+07:00) ghi RAM
available 16,012,836,864 byte, cùng GPU/driver/VRAM, tại
runs/ollama-setup/preflight.json. Hai lần đo RAM không được coi là cùng snapshot.

Đã cài Ollama 0.40.16 từ official release archive, SHA-256
87bfafb2acbc89b2e6a1be0a9043de6aa75fb450696f86bc426e65fc448f788d,
prefix runs/tools/ollama-0.40.16, không đổi hệ thống/driver/CUDA toolkit.
Process serve dưới xuandong, ss xác nhận 127.0.0.1:11434; không có listener
công cộng. OLLAMA_MODELS trỏ models/ollama (Git ignore); một loaded model và
một request song song, context 4096, KV f16, flash attention bật, cloud tắt.

Model duy nhất qwen3:4b-instruct-2507-q4_K_M, Q4_K_M, Apache-2.0, API tags
size 2,497,293,803 byte; digest
0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0.
Show/tags/manifest/license/context được lưu và đối chiếu. Registry pull từng
503, giữ pull-model.log; thử lại cùng tag/cache thành công, không gọi model khác.

Trong sequence runs/one-pass/20261110T150148-657370+0700: CLI ps 14%/86% CPU/GPU,
context 4096; model load log offloaded 31/37 layers to GPU. API ps size
3,172,865,145 byte, size_vram 2,727,346,175 byte. Peak nvidia-smi memory used
2723 MiB. Đây là partial offload; metric API model memory khác board memory.
KV estimate 576 MiB ngoài weights/compute/runtime đã được xét trước tải;
không khẳng định weights đủ để suy full GPU.

Bốn requests sinh thật: static smoke fail, static pilot fail, OSPF pilot syntax
fail và không áp lab, path+regression pilot pass. repair_count=0, không retry.
Model output/lỗi/token/timing trong raw runs; không có eval/repair/CI cuối kỳ.
Lab final restore tại runs/triangle3/evidence/20261110T150631-367518+0700-one-pass-final-restore/.
Service/process/snapshot chỉ phản ánh mốc quan sát; cần status/inspect ở lần dùng tiếp.

Inspect độc lập sau pilot lúc 15:11:16 (+07:00) pass, evidence
runs/triangle3/evidence/20261110T151116-406591+0700-inspect/; lab static base sạch.

## Tái kiểm mở rộng SyNET/Batfish — 2026-11-10

Sandbox bwrap vẫn lỗi trước khi chạy lệnh (`RTM_NEWADDR: Operation not permitted`);
lệnh repo/runtime được chạy sau phê duyệt ngoài sandbox. Không đổi driver, Python
host, Z3 host hoặc Docker network của dự án khác.

Audit 22:19 và inspect 23:17 (+07): sáu container triangle3 Up nhưng R1 thiếu eth1,
inspect trả environment_error. Không suy lab còn đúng từ log pass 15:11 trước đó.
`sudo -n true` báo cần mật khẩu; user nhận chạy runner trong terminal. Chưa có
bằng chứng reset/pilot mới nếu output terminal chưa được cung cấp.

Ollama ban đầu connection refused; đã start lại binary pin 0.40.16 dưới tài khoản
user, loopback 127.0.0.1:11434. API tags xác nhận đúng Qwen tag/digest cũ; không
pull hoặc tải model khác. Batfish chạy container riêng a1-batfish, image digest
trong configs/batfish.json, PyBatfish 2026.9.17.3748 trong runs/batfish-venv.
Tại lần đo sau kiểm thử, RAM khả dụng khoảng 13 GiB, swap 0; Batfish dùng khoảng
775.6 MiB / limit 6 GiB, limit 4 CPU. Service được giữ để user chạy pilot.

SyNET Python 2.7.18 và Z3 4.8.5.0 chỉ trong Docker; bổ sung libgomp1 sau chẩn đoán
ldd, khóa version/hash wheels. Checkout và image build ở runs/ / Docker cache;
không đưa dependency lớn hoặc weights vào Git. Ví dụ BGP timeout, static sau
patch model extraction khớp tám tuple yêu cầu; xem runbook SyNET cho log/exit/time.

## Khảo sát7B — ghi nhận2026-11-18

Qwen2.5:7b-instruct-q4_K_M digest845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e được lưu riêng trongmodels/ollama(ignored).Tokenizer/revisionpin riêng tạiconfigs/tokenizer-qwen25-7b.json;không thayQwen3default. RAM23GiB,GPU RTX2050/4096MiB;snapshotloadedsize5583719627bytes,size_vram2764224593bytes,context12288. Không phảipeakmemory;không xác nhận service luônrunning. [Hardware/metrics/hashđợt này](../results/bgp-completion-work-20261118/summary.json).


## Quan sát chạy Qwen2.5 7B object-repair — 2026-11-22

Máy đo lại: Intel i5-11400H (6core/12thread), RAM23GiB, RTX2050 VRAM4096MiB.
Khảo sát local dùng model `qwen2.5:7b-instruct-q4_K_M`, digest
`845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
Snapshot `/api/ps` lúc callA1 xác nhận context12288, size5583719627bytes,
size_vram2764224593bytes; nvidia-smi khoảng2815MiB used tại thời điểm đó.
Đây là snapshot, không phải peakmemory hoặc bảo đảm đồng thời mọi dịch vụ tải nặng.
[Hardware snapshot local](../runs/bgp-object-7b-paired-20261122-01/hardware-during-call.json).
Không cài model mới/driver; dùng model và tokenizer đã pin từ survey18/11.

Phát hiện counter7B cũ dùngHFtemplate không khớp pinnedOllamatemplate khi có
nhiềusystemmessages. ActualA1=6693tokens, HFcount=6703. SourceOllama
[v0.40.16 template.go](https://github.com/ollama/ollama/blob/v0.40.16/template/template.go#L339-L354)
gom systemmessages với hai newline và templateQwen2.5 dùng `.System` tập trung.
Counter mới `scripts/count_context_qwen25_ollama.py` render theo template text
đãpin, khớp actual6693. Không chỉnh payload hoặc giả tokenAPI; giữ runmismatch,
audit lại responseA1 ở revisionriêng, không sinh lại. Không suy từ lệch10token
rằng model đã bị cắt context; cả hai count cộngoutput3072+margin64 đều vừa12288.
