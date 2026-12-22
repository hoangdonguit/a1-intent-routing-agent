# Lab sáu router nhiều AS

Topology dữ liệu: [sixrouter.json](../../topologies/sixrouter.json). Sáu AS cố định 65001–65006,
bảy link router (vòng tròn và một dây cung R2–R5), ba LAN: H1–R1, H2–R4, H3–R6. Phiên bản FRR,
Alpine và Containerlab dùng đúng bản pin như triangle3. Không có mạng quản trị; điều khiển qua
`docker exec`, không có bridge tạo đường đi tắt. Địa chỉ IP dữ liệu của router do cấu hình FRR
candidate đặt, không bootstrap bằng lệnh host.

`scripts/six_lab.py` dùng lại vòng đời có kiểm quyền sở hữu, chỉ quản lý lab `a1-sixrouter`, và từ
chối deploy hay reset khi triangle3 đang chạy. Candidate phải đủ sáu router và qua parser cùng nạp
thật với mgmtd, zebra, staticd, ospfd, bgpd; IP và gateway của host do hạ tầng cung cấp.

```sh
sudo timeout 180s python3 scripts/lab.py destroy        # tắt triangle3 nếu đang chạy
sudo timeout 600s python3 scripts/six_lab.py reset
python3 scripts/six_lab.py inspect
sudo timeout 180s python3 scripts/six_lab.py destroy
sudo timeout 360s python3 scripts/lab.py deploy         # bật lại triangle3
```

Mặc định `reset` nạp tham chiếu eBGP dev 01; truyền `--configs <thư-mục>` để kiểm bộ cấu hình khác.
Smoke vòng đời và link trực tiếp không phải là chấm intent. Evaluator chung
(`benchmark_evaluator.py`) bổ sung kiểm cô lập, BGP Established và hội tụ, traffic, RIB, prefix,
đối chiếu Batfish. Cần root để tạo veth và netns: người dùng chạy sudo trong Terminal, runner không
đọc hay lưu mật khẩu.

Mốc v2-02: lab thật đã deploy, cả hai tham chiếu eBGP dev đạt cú pháp, Batfish và lab (Established,
RIB, prefix policy, data-plane). Bằng chứng thô ở `runs/dev-acceptance-v2-02/`; đây không phải kết quả
model.
