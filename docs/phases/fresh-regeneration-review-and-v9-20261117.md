# Fresh regeneration BGP02 và bước dev v9 — 2026-11-17

## Kết quả đã chạy

Candidate mới đã qua cả parser FRR, nạp daemon, kiểm tham chiếu route-map và
phạm vi giao thức. Lỗi thiếu định nghĩa map đã được sửa ở lượt này.

Batfish báo environment_error vì `no bgp deterministic-med` không được parser
pin hỗ trợ trên sáu router. Đây là coverage đã biết, không phải service outage.
Không loại dòng này khỏi snapshot hoặc bỏ warning để nhận pass.

Ngoài hai check parser lỗi, Batfish có tám predicted checks fail. Cấu hình còn
deny LAN H3 và áp cùng filter vào inbound, trái intent yêu cầu H1/H3 kết nối.
Các dự đoán khi parser có gap không thay thế lab; chỉ bỏ warning cũng không đủ
để chứng minh candidate đạt. Không cần chạy model lại với cùng request.

[Metric và lỗi](../../results/bgp-deny-policy-v9-20261117/fresh-regeneration-review.json).
Request dùng4939input/2504outputtokens,HTTP386giây;không bị cắt output/timeout.
Đây là diagnostic riêng, không đổi điểm A2 hoặc dữ liệu chính thức.

## Thay đổi có đối chứng tiếp theo

V9 giữ input, topology host/peer facts, model/options như v8; chỉ system prompt
đổi. Inbound dùng map permit không match. Outbound dùng map deny10 match danh
sách prefix cấm, sau đó permit20 cho phần còn lại. Không ban export thì bỏ deny
và giữ permit20. Đây là grammar tổng quát, không chứa IP/ASN/đáp án của ca.
Prompt yêu cầu bỏ optional MED/VRF/redistribution không cần cho tác vụ.

Hai independent reference controls chuyển sang cách biểu diễn policy tương
đương đã qua FRR syntax/scope/Batfish. Controls không gửi tới model và không
được tính là model success; chưa có lab mới cho dạng này. Grader giữ nguyên.
[Payload parity](../../results/bgp-deny-policy-v9-20261117/request-parity.json).

## Lệnh đã kiểm tra

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_v9.sh
```

Không sudo, hai initialcalls trên hai dev BGP; không phải vòng sửa tiếp hoặc
benchmark chính thức. Launcher chặn nếu controls chưa đạt hoặc output đã có,
kiểm context trước generation và giữ log/raw/negative. `--check` đã thử không
sinh model. Kết quả ở `runs/bgp-deny-policy-v9-20261117/generation/summary.json`.
Chỉ chuẩn bị lab nếu đủ điều kiện sau review; không lấy kết quả thuận lợi giữa
nhiều phiên bản và không thay default hoặc primary.
