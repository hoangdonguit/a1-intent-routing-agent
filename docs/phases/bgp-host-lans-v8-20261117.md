> Cập nhật: lệnh lab bên dưới đã được chạy, BGP01 environment_error do17bất
> đồng BF/lab, BGP02 chưa chạy,restorepass. Plan này là lịch sử,không chạy lại.
> [Guard đã sửa và calibration](policy-reference-guard-20261117.md).

# BGP v8: LAN nối trực tiếp từ topology công khai

Ngày ghi nhận: 2026-11-17. Đây là thí nghiệm trên dev, không phải evaluation cuối.

## Lỗi đã quan sát

V7 sinh hai candidate đều qua syntax và kiểm tra phạm vi, nhưng Batfish báo fail:

- BGP01 tạo bộ lọc dù intent không yêu cầu, làm chặn prefix hợp lệ.
- BGP02 chặn được prefix H2 bị cấm nhưng thêm `network` cho LAN ở xa trên router
  trung chuyển. Hai kiểm tra học prefix được phép không đạt.

[Kết quả v7](../../results/bgp-policy-v7-20261117/summary.json) được giữ nguyên.
V7 không được chọn làm mặc định. Không ghép các ca tốt từ nhiều phiên bản thành
một kết quả chưa chạy thực tế.

## Thay đổi v8

Hàm `bgp_host_lan_view` bổ sung `directly_connected_host_lans`, suy trực tiếp từ
liên kết vật lý host/router và subnet interface công khai. Router trung chuyển
có danh sách rỗng. Hàm không đọc intent, oracle hoặc reference để tạo bảng này,
không sinh route hoặc policy, và không sửa dữ liệu đầu vào.

Test kiểm tra danh sách LAN, subnet hai đầu và tính bất biến của topology.
Prompt v8 yêu cầu chỉ dùng `network` cho LAN trong danh sách của chính router;
phân biệt intent không hạn chế export với intent cấm export một LAN. Model vẫn
phải đọc intent tiếng Việt, xác định LAN bị cấm và sinh toàn bộ cấu hình.

So với v7, cả system prompt và biểu diễn topology thay đổi. Không quy kết tác
động cho riêng một yếu tố. Model, seed và options giữ nguyên: context 12.288,
output tối đa 3.072 token, deadline HTTP 900 giây.

## Kiểm chứng

Hai ca khóa trước: `dev_ebgp_prefix_01`, `dev_ebgp_prefix_02`, một initial call
mỗi ca. Output riêng tại `runs/dev-bgp-host-lans-v8-20261117`; giữ raw response,
candidate, token, thời gian và mọi kết quả fail.

[Source sạch](../../results/bgp-host-lans-v8-20261117/source-check/summary.json)
đã kiểm unit/contract tests, validator 32 ca và CLI. Kiểm tra offline không thay
thế lab: chỉ full pass khi đủ syntax, phạm vi, Batfish và lab với đúng candidate.
Không thay baseline mặc định hoặc dữ liệu primary trong thí nghiệm này.

## Kết quả offline và kiểm chứng còn thiếu

BGP01 qua syntax/scope/Batfish; trạng thái tổng vẫn `environment_error` với
`lab_not_run`, không phải full pass. BGP02 qua syntax/scope nhưng Batfish bắt
năm vi phạm prefix H2. Kiểm tra văn bản config cho thấy neighbor tham chiếu
INBOUND/OUTBOUND nhưng không có định nghĩa route-map. Audit này chỉ chẩn đoán,
không thay logic chấm. Cần đối chiếu lab để biết FRR xử lý reference thiếu như
thế nào và giữ mọi bất đồng nếu có.

[Summary](../../results/bgp-host-lans-v8-20261117/summary.json).
143 unit/contract tests, validator và CLI đạt; 4 ops tests đạt. Helper resume đã
sửa để giữ generation timeout từ manifest, không quay về mặc định khi resume.

Đã chuẩn bị replay đủ hai candidate, kiểm hash không quyền trước khi bàn giao:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python scripts/replay_saved_dev_lab.py run --plan runs/bgp-host-lans-v8-lab-20261117/plan.json --out runs/bgp-host-lans-v8-lab-20261117/replay
```

Không gọi model, không sửa candidate. Runner kiểm hash, giữ fail/bất đồng và
phục hồi lab. Nếu output đã tồn tại hoặc lỗi môi trường, giữ để audit, không xóa
để chạy lại. Chưa chọn v8 làm mặc định hoặc công bố tỷ lệ evaluation mới.
