# Kết quả sửa BGP bằng feedback FRR đã calibration

Ngày ghi nhận: 2026-11-17. Hai nhánh dev sửa một lần từ mỗi candidate v8,
không phải benchmark chính thức hoặc hai vòng liên tiếp trên một ca.

| Ca | Syntax/loaded policy | Phạm vi | Batfish | Kết quả |
| --- | --- | --- | --- | --- |
| BGP01 | Pass | Pass | Fail | Có định nghĩa map, nhưng chặn các LAN cần kết nối |
| BGP02 | Fail | Chưa chạy | Chưa chạy | Vẫn thiếu định nghĩa INBOUND/OUTBOUND trên sáu router |

Tổng 0 pass / 2 fail / 0 environment_error. Hai request nằm trong context,
model trả kết quả bình thường; không phải timeout hay hỏng lab. Token đầu vào
14.226, đầu ra 4.589; thời gian HTTP sinh khoảng 1.284 giây, chưa tính tool.
BGP01 thay đổi cả sáu config; BGP02 chỉ sửa R4 và đổi permit-all thành
`permit 0.0.0.0/32`, không phải cách cho phép tất cả prefix.

[Metric, hash và lỗi từng ca](../../results/calibrated-policy-repair-20261117/summary.json).
Không đưa hai candidate này lên lab hoặc chạy lại request y hệt.

## Thử nghiệm kế tiếp có phạm vi nhỏ

Giả thuyết cần kiểm chứng: đưa toàn bộ cấu hình sai cũ vào hội thoại có thể
khiến model giữ những policy sai không thuộc lỗi vừa được tool nêu. Chưa kết
luận đây là nguyên nhân nội bộ của model hoặc model 4B không đủ khả năng.

Đã chuẩn bị một request BGP02 sinh mới từ public intent, topology/base và lỗi
FRR thật, bỏ assistant config cũ. Initial system/input/model/options và error
facts giữ nguyên; chỉ đổi repair contract và chỉ thị. Đây là một diagnostic
regeneration riêng, không ghi đè A2 mặc định hay tính là vòng tiếp theo.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_fresh_repair.sh
```

Không sudo, chỉ một request model, không lab. `--check` đã được thử không sinh.
Kết quả tại `runs/bgp-fresh-policy-repair-20261117/generation/summary.json`,
log tại `runs/bgp-fresh-policy-repair-20261117/terminal.log`. Nếu fail vẫn giữ
nguyên để phân tích; không coi việc thay contract là đã cải thiện cho tới khi
có kết quả. Nếu đạt offline phải lab và kiểm regression trước khi chọn recipe.
