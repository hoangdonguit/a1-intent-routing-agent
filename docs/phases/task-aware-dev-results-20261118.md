# Kết quả đối chứng dev task-aware — 2026-11-18

Đã hoàn tất72/72 lượt,145 model calls:45pass/23fail/4environment_error. Không thay verdict hay chạy lại chọn kết quả. Manifest/source/evidence freeze check đạt. Audit6758file không thiếu; request đầu có cùng hash giữa ba phương pháp và ba repeat trên mỗi ca. Final restore có hồ sơ tại run/restore.json.

| Phương pháp | Pass/24 | Fail | Environment error |
|---|---:|---:|---:|
|B1|15|9|0|
|A1|15|8|1|
|A2|15|6|3|

| Nhóm | B1 pass/6 | A1 pass/6 | A2 pass/6 |
|---|---:|---:|---:|
|Static|3|3|3|
|OSPF|6|6|6|
|eBGP/prefix|0|0|0|
|Path/regression|6|6|6|

Tỷ lệ fullpass62,5% ở cả ba phương pháp. Không có fail→repair→fullpass trong batch này. A2 sửa được syntax BGP nhưng chưa đạt toàn bộ intent. BGP01 demo lịch sử vẫn giữ riêng; không dùng thay kết quả batch mới. So với dev v4(30/72pass), batch mới45/72pass, nhưng thay đồng thời prompt/input view/feedback/timeout nên không quy mức tăng cho riêng một thành phần.

## Nguyên nhân đã xác nhận

- Static01: next-hop sinh sai. Ví dụ R1 round5 A2 repeat0 dùng10.0.23.1/10.0.23.2 dù các kết nối trực tiếp là10.0.12.0/30 và10.0.13.0/30. Lab và Batfish đều không tìm được đường. Sau đủ ngân sách vẫnfail.
- Static01 A1 repeat1: reset isolation phát hiện host route đổi. Wi-Fi chuyển từ172.18.8.82/gateway172.18.8.103(linkdown) sang192.168.1.40/gateway192.168.1.1. Giữenvironment_error, không quy model fail.
- BGP initial: FRR từ chối exit-address-family sau remote-as đặt sai context. B1 không sửa; A1 chỉ nhậnFAIL chưa sửa được.
- BGP01 A2: sửa syntax xong nhưng thiếu một số prefix bắt buộc. Snapshot cuối kernelFIB ổn định, peersEstablished nhưng protocol_readyfalse vì còn thiếu route bắt buộc; timeout không đồng nghĩa lỗi máy. Có hai bất đồng: prefixR2:192.168.2.0/24 và hướngH1reachability đượclab quan sát nhưng Batfishfail. Giữenvironment_error theo hợp đồng, chưa xác định lớp gây bất đồng; không chọn bên thuận lợi. Có lỗi cấu hình đồng thời nên sửa adapter chưa chứng minh fullpass.
- BGP02 A2: qua syntax rồi vẫn truyền192.168.2.0/24 đến các router bị cấm; lab/Batfish phát hiện prefix policy không đạt. Không mở lần sửa thứ6.

## Chi phí và thống kê

494603 input tokens,170109 output tokens đo được; tổngLLM24738,38giây(6,87giờ), verifier3470,18giây; tổng thời gian trajectory28248,70giây(7,85giờ). Không tính startup/pretrial health thành chi phí trajectory.145calls được ghi, không suy từ ngân sách312calls.

Bootstrap10000mẫu theo cụm ca trong nhóm, giữ repeat ghép cặp: A1−B1=0,CI95%[0,0],8ca/23cặp repeat chấm được,1cặp lỗi môi trường; A2−B1=0,CI[0,0],7ca/21cặp repeat,3cặp lỗi môi trường. CI hẹp do các cặp quan sát có cùng verdict, không chứng minh hai phương pháp tương đương trên bài toán mới. Dev chỉ2ca/nhóm, không suy thành hiệu quả trên24eval.

## Việc tiếp theo

1. Chưa chạy eval mới: recipe hiện tại chưa cải thiện hiệu quả tự sửa. Giữ bản khóa làm kết quả âm tính.
2. Tách BGP01 bất đồng thành calibration offline bằng đúng candidate đã lưu: kiểm tra default policy, route-map và route propagation của snapshot so với running-config/RIB. Dùng control đúng và lỗi gieo độc lập trước khi đổi adapter; nếu đổi logic chấm phải phiên bản mới/regrade riêng.
3. Kiểm tra feedback thực sự gửi model ở static01 và policy BGP02; đo việc lặp cấu hình/vi phạm thay vì chỉ thêm chỉ dẫn. Mọi thử nghiệm mới phải có giả thuyết/phạm vi cố định, giữ batch này.
4. Lỗi reset Wi-Fi xử lý ở vận hành: kiểm tra route ổn định trước replay, không bỏ assertion isolation. Nếu re-evaluate candidate dở phải run riêng; không bù các vòng chưa sinh bằng suy đoán.

Không cần người dùng chạy lại72lượt hoặc các lệnh cũ ngay lúc này. Chưa sẵn sàng nộp.

Bằng chứng: [audit](../../results/dev-task-aware-20261118/audit.json), [metrics](../../results/dev-task-aware-20261118/metrics/summary.json), [paired bootstrap](../../results/dev-task-aware-20261118/paired-bootstrap.json). Rawrun:`runs/dev-task-aware-controlled-20261118`.
