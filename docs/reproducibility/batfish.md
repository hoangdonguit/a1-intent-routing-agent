# Batfish và evaluator chung

Nguồn chính thức: [setup](https://batfish.readthedocs.io/en/latest/getting_started.html),
[formats](https://batfish.readthedocs.io/en/latest/formats.html),
[forwarding](https://batfish.readthedocs.io/en/latest/notebooks/forwarding.html),
[topology](https://batfish.readthedocs.io/en/latest/notebooks/topology.html).
Pin image digest/version trong `configs/batfish.json`; PyBatfish 2026.9.17.3748
và dependency lock trong `tools/batfish-requirements.lock.txt`. Không dùng latest.
Container riêng `a1-batfish`, port loopback 9996, 6 GiB RAM/4 CPU. Trước chạy máy
có khoảng 13 GiB RAM khả dụng; Ollama/labs chạy tuần tự, không đổi Docker host.

## Snapshot và calibration

Snapshot gồm nguyên lệnh candidate FRR, hosts JSON (IP/prefix/default gateway)
và Layer-1 physical links lấy từ topology. Không thêm IP bị candidate bỏ quên.
Standalone FRR với RANCID frr bị Batfish báo known-but-unsupported; cấu hình
không header bị nhận nhầm Cisco. Hai lần lỗi đều được giữ.

Dùng Cumulus concatenated wrapper để chọn grammar FRR được hỗ trợ. Hai phép
chuẩn hóa được ghi từng dòng trong artifact: `exit` thành delimiter `!`;
`no shutdown` thành trạng thái mặc định Active=true, được kiểm độc lập cùng IP
trên mọi interface. Không bỏ qua warning để cứu kết quả: warning chưa biết,
initIssues hoặc thiếu topology/model vẫn là environment_error. Quy tắc này chỉ
áp sau syntax gate FRR thật. Đây là mô hình subset FRR, không khẳng định mọi
lệnh FRR 10.7.1 tương thích Cumulus/Batfish.

Kiểm toàn bộ interface IP/Active; tập cạnh Layer-3 phải khớp hai chiều chính xác,
không chỉ đếm số cạnh. Truy vấn initIssues, parseWarning, routes, reachability,
traceroute, OSPF area/cost/passive. Prefix presence/absence kiểm RIB/protocol;
absence của prefix không được gọi là chứng minh mọi gói mạng bị chặn.
Reference eBGP dùng prefix-list qua route-map. Neighbor prefix-list trực tiếp
được FRR chấp nhận nhưng grammar Batfish không nhận: giữ environment_error cho
candidate dùng cú pháp đó; không tự đổi output LLM sang cú pháp khác để cứu.

## Reachability, ECMP và bất đồng

Batfish traceroute là một chiều; missing return route giữ forward pass/reverse
fail. Nó không thay thế ping hai chiều hoặc hội tụ runtime. Mỗi traffic kiểm
reachability và inventory traces; all_paths chỉ pass nếu TraceCount bằng số
trace thực nhận, mọi disposition ACCEPTED và mọi node-path khớp. Traces bị cắt
hoặc rỗng là không đủ bằng chứng. Không suy từ một trace khi có nhiều nhánh.
Đây là các flow ICMP cụ thể của oracle trong mô hình, không là mọi loại traffic.
Lab ECMP exhaustive còn unsupported; full case không pass nếu lab không đủ bằng chứng.

`evaluation.combine` giữ từng tool/check/expected/observed/evidence và các status.
Thiếu tool, thiếu evidence, unsupported và bất đồng cùng property_id đều giữ
trạng thái environment_error. Không bỏ lỗi bên nào hoặc lấy kết quả thuận lợi.
Các routing violations có bằng chứng là fail; lỗi hạ tầng không gửi model.
Syntax fail là gate fail có bằng chứng, không apply lab. Candidate đã syntax pass
được reset lab sạch trước apply qua runner có kiểm soát, không chạy shell model.

Suite thật `runs/batfish/calibration-01/`: 8/8 assertion đúng, ba reference pass;
syntax fault environment_error/parse, return-route/wrong-path/regression/ECMP
fault fail. Wrong-path vẫn reachable. Đối chiếu log lab lịch sử, ECMP lab báo
unsupported trong khi Batfish chỉ ra nhánh sai: giữ cả hai, không gọi full pass.
Chưa có đối chiếu lab mới tại mốc audit: triangle3 đang Up nhưng thiếu eth1 R1.

## Lệnh

```sh
python3 -m venv runs/batfish-venv
runs/batfish-venv/bin/pip install -r tools/batfish-requirements.lock.txt
docker run -d --name a1-batfish --memory 6g --cpus 4 \
  -p 127.0.0.1:9996:9996 \
  batfish/batfish@sha256:105a13d2f6581c7eb82cc36c413c09cdb81044f210f9155f5bf1d148aa726dbb
timeout 360s runs/batfish-venv/bin/python scripts/batfish_suite.py runs/batfish/new-calibration
env A1_BATFISH_SUITE=runs/batfish/new-calibration PYTHONPATH=src \
  python3 -m unittest discover -s tests/integration -p test_batfish_evidence.py -v
```

Tên output/container phải mới; không xóa log/container dự án khác để chạy lại.
Tests integration thiếu biến trỏ run thật skip có lý do; mock không là bằng chứng.


## Phục hồi sau shutdown và readiness của benchmark

Container hiện có policy no; không suy dịch vụ tự sống sau reboot. Dùng pinned
venv chạy `scripts/batfish_health.py --start --out <run-moi>` để kiểm digest/ID,
start existing container nếu cần và chờ version+initIssues+routes reference thật.
Không pull/recreate hoặc đổi global restart policy trong bước này.
Runner dùng readiness có timeout trước mỗi trial mới và dừng campaign sau
terminal batfish_environment, lưu infrastructure-stop.json và finally restore;
không retry generation. Coverage parser/disagreement vẫn giữ phân loại cũ.
Thay source làm manifest khác freeze cũ: cần operational freeze/output mới,
không sửa manifest lịch sử để --resume. Xem
[audit chính thức](../phases/official-evaluator-audit-20261112.md) để có bằng chứng
shutdown, giới hạn của Batfish-only và lệnh8 full replay bằng Terminal sudo.
