# Giai đoạn kiểm chứng — syntax + lab

Phạm vi hiện thực: FRR 10.7.1 pin tại `labs/triangle3/images.lock.json`, topology
triangle3, IPv4 static/OSPF/path/regression. Chưa có Batfish, model hoặc vòng sửa.
Kết quả pass của hai tool không là kết quả đủ ba tool cuối kỳ.

## syntax_checker

`src/a1_intent_routing/verifiers.py` dùng đúng image đã khóa ID/digest. Mỗi bộ
phải đủ R1/R2/R3; mọi router được kiểm. Cấu hình được sao chép vào thư mục run,
không nạp trực tiếp source hoặc oracle vào tool syntax.

1. Container `--network none` chạy `vtysh -C -f /etc/frr/frr.conf` với vtysh.conf
   được cung cấp. Cơ chế được đối chiếu với help thực của binary 10.7.1 và
   [source vtysh_main.c đúng tag](https://github.com/FRRouting/frr/blob/frr-10.7.1/vtysh/vtysh_main.c).
2. Container kiểm thử riêng, không gắn host network hoặc lab thực nghiệm, khởi
   động mgmtd/zebra/staticd/ospfd từ config trống. Sau khi đủ daemon, dùng
   `vtysh -f /tmp/candidate.conf`, lưu output và running-config; container bị
   xóa sau kiểm. Chỉ cấp NET_ADMIN/NET_RAW/SYS_ADMIN trong namespace container;
   không mount Docker socket hoặc namespace host.
3. Dựa trên parser/daemon thật và diagnostic FRR, không regex cấu hình hoặc
   JSON schema. Exit code 0 chưa đủ: lỗi FRR có thể chỉ xuất ra stderr. Chỉ chấp
   nhận chính xác note idempotent “No changes found to be committed!” đã quan
   sát; diagnostic khác và exit code lỗi vẫn bị từ chối.

[FRR integrated configuration](https://docs.frrouting.org/en/stable-10.7/basic.html)
và [VTYSH](https://docs.frrouting.org/en/stable-10.7/vtysh.html) mô tả mô hình nạp
qua daemon sockets; không suy rằng -C của một binary kiểm mọi backend. Checker
hiện chỉ tuyên bố parser integrated + load vào bốn daemon nêu trên; không chứng
minh route cài kernel, đường đi hoặc mọi daemon/tính năng FRR khác. Daemon cần
thiết chưa chạy/không hỗ trợ phải là environment_error. Không chạy -C của từng
daemon với nguyên integrated config vì grammar của chúng khác nhau.

Probe hợp lệ/static/OSPF và negative syntax dùng image thật; xem progress cho
run ID. Vấn đề thiếu vtysh.conf và note idempotent từng làm các probe đầu lỗi;
log gốc được giữ, không ghi đè.

## lab_ping_tester

Runner chỉ reset/apply khi syntax checker pass đầy đủ. Configs được freeze tại
run directory; reset destroy riêng lab a1-triangle3, tạo container mới, chép
candidate vào runtime và dựng lại link. Không merge với cấu hình cũ. Router IP
trong lượt verification phải do FRR config đặt; runner bỏ các lệnh bootstrap
`ip address replace` của router để tránh che lỗi candidate. Host IP/gateway giữ
đúng topology. Mọi node network-mode none; không có bridge quản trị đi tắt.

Sau nạp: kiểm hạ tầng, đợi kernel FIB ổn định; OSPF chờ hai láng giềng Full mỗi
router và đủ route OSPF được yêu cầu trước khi chốt snapshot, với timeout 60s. Thu kernel FIB JSON, FRR RIB JSON, OSPF neighbor/interface
JSON và running-config. Parser JSON được đối chiếu với output thật của 10.7.1;
fixture có provenance chỉ dùng unit tests. Pilot OSPF kiểm area 0, cost 10 và
LAN eth3 passive theo input công khai, cùng RIB protocol/next hop theo oracle.

Mỗi traffic check giữ chiều độc lập:

- Ping ICMP có source interface và hai echo để đo reachability.
- ICMP traceroute numeric với source IP/interface, một probe/TTL, ánh xạ từng
  IP hop về node từ topology; required_path phải khớp đầy đủ, kể cả hai đầu host.
  Không dùng ping hoặc control-plane để thay bằng chứng đường đi dữ liệu.
- Kernel FIB kiểm multipath theo longest-prefix match. Với FIB không multipath,
  traceroute đầy đủ là bằng chứng đường đi thực; all_paths/any_path có cùng một
  nhánh khả dụng trong phạm vi pilot. Stars/địa chỉ lạ/trace không đủ trong khi
  ping thành công trả environment_error. Ping đã chứng minh không có phản hồi
  cho yêu cầu reachable=true thì check reachability/path thất bại, giữ trace.
- ECMP thực: hiện chưa có cơ chế bao phủ toàn bộ flow/nhánh bằng data plane.
  Phát hiện multipath cho traffic có required_path thì trả environment_error
  và unsupported, với FIB + traceroute thật. Không coi vài probe là bằng chứng
  all_paths; any_path dưới ECMP cũng chưa được tuyên bố hỗ trợ. Lỗi gieo ECMP
  kiểm chính hành vi không cho pass giả này, không chứng nhận ECMP đã hỗ trợ.
- Yêu cầu reachability=false không được chứng minh chỉ bằng ping thất bại:
  negative reachability proof chưa hỗ trợ, trả environment_error.

Regression chấm riêng; nếu không có check regression, lưu inventory rỗng thật.
Ca path kiểm base regression riêng trước lượt solution sạch; không gọi base
regression-only pass là full intent pass. Mỗi reset lưu IDs trước/sau, hash
source, container dự án khác, network IDs và route host để kiểm isolation.

## Kết quả và lệnh tái lập

Report gồm tool/status/coverage/unsupported/checks/errors/artifacts và thời gian.
Mỗi check có device/property/expected/observed/evidence/status. Status tổng ưu
tiên environment_error khi mất tool/timeout/thiếu bằng chứng hoặc unsupported;
vi phạm thuộc tính có bằng chứng là fail; chỉ pass khi đủ checks có evidence.

Từ root repo:

```sh
timeout 180s python3 scripts/verify_dev.py syntax --case dev_static_01
timeout 180s python3 scripts/verify_dev.py syntax --case dev_ospf_01
sudo timeout 300s python3 scripts/verify_dev.py case --case dev_ospf_01
sudo timeout 1200s python3 scripts/verify_dev.py suite
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
# Thay RUN bằng thư mục suite thực có suite.json, không dùng fixture giả:
timeout 30s env A1_LIVE_SUITE=runs/verifiers/RUN PYTHONPATH=src python3 -m unittest discover -s tests/integration -v
```

Có thể chỉ định `--configs PATH` cho syntax/case. Case đơn để lại candidate đang
chạy; suite tự khôi phục static base sau các lượt. Nếu sudo cần mật khẩu, chạy
lệnh trong terminal; agent không đọc/lưu mật khẩu. Timeout là giới hạn kỹ thuật
cho lệnh/tool, không là lịch làm việc.

Suite gồm ba reference, path base-regression, sai cú pháp, thiếu return route,
sai đường đi vẫn ping được, phá regression vẫn giữ intent mới, và multipath
unsupported. Lỗi gieo chỉ nằm trong runs/. Expected fail của negative control
là assertion phát hiện lỗi, không được đưa vào numerator benchmark thành công.
Raw commands/config lỗi/results được giữ trong runs/verifiers/. Không sửa oracle
để làm reference đạt. Trạng thái xác minh reference được ghi theo từng phần
trong reference_configs/README.md và docs/progress.md, không bỏ UNVERIFIED chung
cho phần chưa có bằng chứng.
