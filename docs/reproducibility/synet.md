# SyNET B0: phạm vi tái lập

Nguồn: [website tác giả](https://synet.ethz.ch/), [paper CAV 2017](https://arxiv.org/abs/1611.02537),
[repository Apache-2.0](https://github.com/nsg-ethz/synet).
Commit `8d5c424ef4395cf6003b7a1846c03a16fd6bdc20`; tác giả Ahmed El-Hassany,
Petar Tsankov, Laurent Vanbever, Martin Vechev. Giữ upstream license/attribution
trong checkout; repo này chỉ version hóa Dockerfile, patches và adapters.
Không dùng reference hay template làm output B0.

## Môi trường và ví dụ tác giả

Python 2.7.18 trong Docker digest cố định; Z3 4.8.5.0, NetworkX 1.11 và toàn bộ
Python dependency có version/hash tại `tools/synet/requirements.lock.txt`.
`libgomp1=8.3.0-6` từ Debian buster archive chỉ trong container. Python/Z3 host
không bị thay đổi. Lần đầu cài được nhưng loader Z3 thiếu libgomp; `ldd` xác
nhận nguyên nhân. Giữ log tại `runs/synet-audit/`.

Ví dụ nguyên bản `examples/simple.logic` + `simple-req.logic`, `-m bgp`:
exit 124, wall 266.379 s ở lượt dùng timeout CLI 180 s. Docker CLI timeout
không dừng container ngay; đã dừng đúng container của lượt thử. Runner mới dùng
subprocess timeout rồi stop container có tên riêng; giữ lỗi/command/time thật.
Log cho thấy SAT/backtracking giữa các strata, không có config được chứng nhận.
Không diễn giải các dòng UNSAT trung gian thành mạng thật vô nghiệm.

Ví dụ nguyên bản `examples/CAV-experiments/gridrand3-static-1.logic` và
`gridrand3-static-1-req.logic`, `-m static`: exit 0, wall 0.465 s, có cấu hình
Cisco/GNS3, nhưng model export gốc rỗng. Vì vậy exit 0 chưa là tái lập đúng.
Patch `z3-finite-model.patch` đọc các tuple đúng từ model Z3 bằng phép evaluate
trên miền hữu hạn của SetStaticRoute/Fwd. Không đổi Datalog/constraints/search.
Patch `export-model.patch` thêm export JSON tùy chọn, trước renderer gốc.
Lượt sau patch exit 0; 8 static tuple khớp 8 yêu cầu tác giả. Log và JSON thật:
`runs/synet-audit/patched-static.{log,json}` và `upstream/static-model.json`.
Cần kiểm thêm trên phiên bản Z3 lịch sử trước khi suy rộng compatibility patch.

Renderer gốc cấp IP/interface/AS và tạo Cisco/GNS3; không phải renderer FRR.
Adapter dự án dùng tuple solver + ánh xạ IP/link công khai, không đọc config
Cisco để suy lời giải, không tìm đường, không lấy `solution/` hay oracle.
Tuple không kề nhau hoặc thiếu ánh xạ trả adapter_error, không được sửa hộ.

## Coverage

`verified_supported` dưới đây là phạm vi model + adapter + syntax/Batfish đã thử,
không bao hàm giao thức ngoài static. Legacy static/path đã có lab thật;
coverage benchmark v2 phải đọc từng record, không suy từ phiên bản cũ.

| Yêu cầu | Trạng thái | Bằng chứng / giới hạn |
| --- | --- | --- |
| Static | verified_supported | Ví dụ tác giả sau patch; dev_static_01 solver/render/FRR syntax/Batfish pass |
| OSPF | not_yet_verified | README: -m ospf gồm static+OSPF; chưa xác minh cách cấm hoàn toàn static và renderer OSPF |
| BGP | not_yet_verified | Paper/model có BGP; simple BGP timeout; original renderer gán AS riêng, chưa có adapter FRR phù hợp multi-AS |
| Đường đi bắt buộc | verified_supported | Fwd facts lấy trực tiếp path công khai; static all_paths loại các next-hop khác tại điểm được yêu cầu; dev path Batfish pass |
| Bảo toàn kết nối cũ | verified_supported | Public base SetStaticRoute cố định + public regression traffic; legacy dev_path_regression_01 syntax/Batfish/lab pass |
| Prefix policy | not_yet_verified | BGP preference trong paper không tự chứng minh FRR eBGP/prefix-list policy phù hợp |
| Nền cố định / phần sửa | verified_supported | Chỉ static subset: giữ nguyên base text, thêm đúng tuple solver; interface/gateway cố định; chưa có generic config freeze |

Adapter trả unsupported cho OSPF/BGP/negative/no-path/any_path ngoài subset.
Không chuyển unsupported thành pass hoặc loại khỏi mẫu số coverage. Token B0 là
`not_applicable`; status solver_unsat chỉ nói về mô hình SyNET của lượt đó.
Các lượt static/path có solver time 0.364/0.415 s ở run đầu; timing adapter,
solver và total riêng trong record. Hai trial legacy static/path sau đó đạt evaluator syntax/Batfish/lab chung;
`verification_pending` chỉ là trạng thái trung gian solver/render, không tự
chuyển thành pass. Summary tại results/legacy-structured-pilot.json.

## Tái lập

```sh
python3 scripts/prepare_synet.py
python3 scripts/synet_pilot.py --case dev_static_01 \
  --checkout runs/dependencies/synet-v2 --out runs/synet-dev/static-new
python3 scripts/synet_pilot.py --case dev_path_regression_01 \
  --checkout runs/dependencies/synet-v2 --out runs/synet-dev/path-new
```

Seed v2 khóa SMT/SAT random_seed=539, PYTHONHASHSEED=539, unrolling_limit=5 và solver timeout=120 s; xem configs/synet.json/seed.patch. Bốn dev static/path đã solver/render thành công, còn theo dõi full evaluator v2.

Script prepare từ chối ghi đè checkout cũ, fetch đúng commit và kiểm/apply từng
patch. Dependency checkout, wheels, image và raw output ở ngoài Git. Chạy solver
lặp chỉ đo ổn định/time của cùng ca, không tạo bài toán mới.
Chưa cần quyết định baseline thay thế: giữ B0 SyNET trên coverage static hiện có;
coverage OSPF/BGP là việc còn mở, không được thay bằng baseline tự viết.
