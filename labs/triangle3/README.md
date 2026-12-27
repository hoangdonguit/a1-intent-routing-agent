# Lab tam giác — hạ tầng Containerlab

Phạm vi: R1/R2/R3 và H1/H2/H3 theo [topology nguồn](../../topologies/triangle3.json).
Đây là bootstrap để kiểm container, FRR và link trực tiếp; không chấm intent,
OSPF, path constraint hoặc regression. Không cài FRR trực tiếp lên máy host.

## Phiên bản và nguồn

[images.lock.json](images.lock.json) ghi tag, registry digest, image ID linux/amd64
và checksum binary/archive. Topology dùng tag kèm digest, không dùng latest.

- Containerlab 0.83.0, commit fb20edd45; binary chính thức cài cục bộ tại
  `runs/tools/containerlab-0.83.0/containerlab`, không thêm SUID hoặc đổi group.
- Router: `quay.io/frrouting/frr:10.7.1`, FRR thực báo `10.7.1_git`.
- Host: Docker Official Image `alpine:3.24.4`; BusyBox có ip/ping/sleep, không
  cần cài package khi khởi động. Công cụ ip BusyBox không hỗ trợ JSON, nên
  inspect dùng `ip -o -4 address` và lưu stdout thật.

Lựa chọn dựa trên tài liệu chính thức đã tra ngày 2026-11-10:
[Containerlab installation](https://containerlab.dev/install/),
[release 0.83.0](https://github.com/srl-labs/containerlab/releases/tag/v0.83.0),
[Linux kind](https://containerlab.dev/manual/kinds/linux/),
[network management](https://containerlab.dev/manual/network/),
[FRR images](https://containerlab.dev/manual/kinds/frr/),
[FRR 10.7.1 release](https://github.com/FRRouting/frr/releases/tag/frr-10.7.1),
[FRR daemons](https://docs.frrouting.org/en/latest/setup.html),
[Alpine official image](https://hub.docker.com/_/alpine).

Dùng Linux kind với image FRR plain và explicit daemons/binds; không cần SSH
server của image containerlab-native. Không chạy script setup cài cả Docker.
Binary được đối chiếu checksum release chính thức và hash trong lock.

## Interface và cấu hình khởi động

[triangle3.clab.yml](triangle3.clab.yml) dùng cú pháp JSON hợp lệ với YAML parser
của Containerlab để không cần dependency YAML trong Python.

| Node | Interface dữ liệu | Địa chỉ |
| --- | --- | --- |
| R1 | eth1 / eth2 / eth3 | 10.0.12.1/30 / 10.0.13.1/30 / 192.168.1.1/24 |
| R2 | eth1 / eth2 / eth3 | 10.0.12.2/30 / 10.0.23.1/30 / 192.168.2.1/24 |
| R3 | eth1 / eth2 / eth3 | 10.0.13.2/30 / 10.0.23.2/30 / 192.168.3.1/24 |
| H1 | eth0 | 192.168.1.10/24, default via 192.168.1.1 |
| H2 | eth0 | 192.168.2.10/24, default via 192.168.2.1 |
| H3 | eth0 | 192.168.3.10/24, default via 192.168.3.1 |

Mọi node có `network-mode: none`; `mgmt.skip-when-unused: true` và
`external-access: false`. Không có interface/IP quản trị qua bridge. `eth0`
của host là dữ liệu, router chỉ có eth1/2/3 cùng loopback. Quản trị bằng
`docker exec`; địa chỉ N/A trong bảng Containerlab là địa chỉ quản trị, không
phải thiếu IP dữ liệu. Thiết kế này tránh đường đi tắt qua mạng quản trị,
không tạo Docker management network hoặc thay firewall/route host.

Router bật IPv4 forwarding, host tắt; rp_filter tắt trong namespace container.
Không thay sysctl của máy host bằng script dự án. Containerlab tạo veth/netns
riêng, không nối interface vật lý. Containerlab có thể tạo file SSH riêng lab
`/etc/ssh/ssh_config.d/clab-a1-triangle3.conf` như log deploy; không dùng SSH này
cho phép kiểm. Destroy chỉ được gọi với topology cụ thể của lab.

`prepare` sao chép static base vào `runs/triangle3/config/R*/frr.conf`, thêm
[frr/daemons](frr/daemons) và vtysh.conf, rồi kiểm bằng vtysh dry-run trong
container tạm `--network none` trước deploy. Không bind source/solution vào lab.
FRR startup chỉ chown/chmod bản sao runtime. OSPF/BGP tắt; zebra/staticd/mgmtd
và watchfrr chạy. Cấu hình nền không có route LAN xa. Script chưa nhận tham số
áp reference solution hoặc output model.

## Lifecycle

Từ root repo, sau khi đọc phạm vi lệnh:

```sh
# Cài binary cục bộ, kiểm checksum; không cần sudo, không cài lại Docker.
timeout 200s python3 scripts/install_containerlab.py
# Tải đúng image đã khóa; không đổi tag/digest để chữa lỗi pull.
timeout 240s docker pull quay.io/frrouting/frr:10.7.1@sha256:e995beaa50fdc9edb35eadcfefa29b7f062cc06f2b812613789b68fa541554d2
timeout 180s docker pull alpine:3.24.4@sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf
# Deploy gồm chuẩn bị bản sao, dry-run, tạo lab, inspect và direct-link smoke.
sudo timeout 240s python3 scripts/lab.py deploy
# Inspect không cần sudo nếu tài khoản truy cập Docker được.
timeout 120s python3 scripts/lab.py inspect
# Reset: destroy riêng lab, tạo lại runtime từ static base, deploy và smoke.
sudo timeout 360s python3 scripts/lab.py reset
# Destroy riêng lab; giữ evidence/runtime và các image đã tải.
sudo timeout 150s python3 scripts/lab.py destroy
```

Chỉ chạy deploy khi lab chưa tồn tại; nếu có, script yêu cầu dùng reset.
`prepare` cũng có thể chạy riêng khi lab chưa tồn tại, nhưng bản sao đã được
FRR đổi ownership có thể cần sudo để tạo lại. Không tự đọc/ghi mật khẩu sudo;
nếu cần mật khẩu, chạy lệnh trong terminal. Không dùng privileged helper để
thay bước cấp quyền. Không gọi destroy --all, docker prune hoặc xóa image.

Script kiểm tên lab và label sở hữu trước thao tác; gặp container cùng tên
không đúng label hoặc node ngoài danh sách sẽ từ chối. Mọi command có timeout,
stdout/stderr/exit code/thời gian lưu vào `runs/triangle3/evidence/<timestamp>-<action>/`.
`summary.json` kèm hash trước/sau của topology, input/oracle và reference gốc.
`direct-link-smoke.json` chỉ ghi pass khi đủ container, IP/link/gateway/forwarding,
FRR version/daemon và 12 probe trực tiếp qua interface dữ liệu (6 link × 2 chiều).
Lỗi hoặc thiếu container là environment_error; inspect không tự deploy/chữa lab.

## Bằng chứng và giới hạn

Xem [tiến độ](../../docs/LICH_SU_PHAT_TRIEN.md) và [môi trường](../../docs/MOI_TRUONG.md)
cho mốc chạy thực tế. `runs/` và `clab-a1-triangle3/` bị Git ignore; không coi log
runtime hoặc cấu hình trong container là reference đáp án. Ở mốc bootstrap, reference solutions/oracle chưa được xác minh. Kết quả kiểm
syntax+lab và lỗi gieo sau đó nằm trong [trạng thái reference](../../reference_configs/README.md).
Không có kiểm chứng Batfish, inference, intent hoặc remote-host connectivity
trong smoke hạ tầng này.
