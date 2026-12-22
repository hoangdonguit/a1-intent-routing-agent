# Cấu hình tham chiếu cho các ca dev ban đầu

Cấu hình viết tay, không phải output của LLM. `solution/` là bộ cấu hình đầy đủ cho cả ba router
(không phải patch); `base/` là cấu hình nền. Không gửi `solution/` hay oracle cho model.

Bằng chứng ngày 10/11/2026: suite `20261110T142207-982267+0700`, FRR 10.7.1_git đã pin.
[verification.json](verification.json) ghi phạm vi, hash cấu hình lúc kiểm và hash hiện tại. Sau khi
kiểm chỉ đổi comment nhãn; mọi dòng lệnh giữ nguyên.

| Bộ cấu hình | Kiểm cú pháp | Kiểm lab theo oracle | Chưa xác minh |
|---|---|---|---|
| dev_static_01/solution | Pass cả ba router | Reachability và đường bắt buộc hai chiều: pass | Batfish |
| dev_ospf_01/solution | Pass cả ba router | Hai chiều, RIB và area OSPF, cost, LAN passive: pass | Batfish |
| dev_path_regression_01/solution | Pass cả ba router | Intent hai chiều và hồi quy H3/H2 hai chiều: pass | Batfish |
| dev_path_regression_01/base | Pass cả ba router | Hồi quy H3/H2 trước thay đổi: pass | Intent H1/H2 (không yêu cầu ở nền); Batfish |
| dev_static_01/base | Dry-run và link đã kiểm | Chỉ smoke hạ tầng | Checker và oracle đầy đủ; Batfish |
| dev_ospf_01/base | Chưa kiểm riêng | Chưa kiểm riêng | Giữ UNVERIFIED |

Nhãn VERIFIED chỉ áp cho phần cú pháp và lab nêu trong bảng, trong ngữ cảnh cả bộ ba router. ECMP
chưa có kiểm tra data-plane đầy đủ nên được báo `environment_error`.

Nội dung: solution static và path thêm route H1↔H2 qua R1–R2; path giữ tuyến H3↔H2 qua R3–R2. OSPF
quảng bá ba LAN ở area 0, cost 10, eth3 passive, không có static route tới LAN xa. Router bật IPv4
forwarding và đúng daemon theo ca; mạng quản trị tắt; không dùng default route trên router để che
thiếu đường về.

Lỗi gieo (chỉ trong `runs/`): sai cú pháp, thiếu route chiều về, sai đường đi nhưng vẫn ping được,
phá hồi quy nhưng giữ intent mới. Tất cả đều bị phát hiện. Không đổi oracle để đạt; log các lượt thất
bại được giữ và không dùng làm số liệu LLM. Quy trình tái lập:
[docs/phases/03-verification.md](../docs/phases/03-verification.md).
