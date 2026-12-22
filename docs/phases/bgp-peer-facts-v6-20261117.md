# Cải thiện BGP bằng public peer facts — 2026-11-17

## Nguyên nhân và thay đổi

V5 initial và một lượt A2 sửa trên cả hai dev BGP vẫn dùng IP cục bộ R1 làm
neighbor. Feedback có `neighbor_address_is_local` nhưng model không sửa được.
Không tự rewrite cấu hình để biến kết quả model thành pass.

`bgp_peer_view` suy bảng `inter_as_physical_peers` từ topology và fixed ASNs
công khai: mỗi hàng ghi remote node, địa chỉ đầu xa bỏ prefix length và ASN
của đầu xa. Host và link cùng ASN không thuộc bảng inter-AS. Hàm từ chối thiếu
ASN hoặc địa chỉ đầu xa trùng địa chỉ local; giữ topology đầu vào bất biến.
Không sinh route, route-map, prefix policy hoặc đọc oracle/reference.

Recipe `prompts/frr-bgp-v6-peer-facts.txt` yêu cầu dùng bảng của đúng router
cho mọi neighbor/activate/policy attachment; grammar và policy còn lại giữ
hướng v5. Đây là thay đổi đồng thời prompt và biểu diễn public facts, không
được gán tác động cho một yếu tố riêng. Không phải SyNET hoặc solver thay thế.

## Kiểm chứng và giới hạn

Hai ca khóa trước chạy: dev_ebgp_prefix_01 và02; một initial call/ca.
Cùng model/digest/seed/options với v5; context12288,output3072,deadline900giây.
Raw output/candidate/tool reports lưu tại `runs/dev-bgp-peer-v6-20261117`.
Mọi syntax fail dừng trước BF/lab. Qua syntax/BF cũng chưa là full pass nếu
chưa có lab thật. Không thay defaultv1 hoặc số liệu gốc; không tune trên eval.

[Test source sạch](../../results/bgp-peer-v6-20261117/source-check/summary.json)
kiểm tra unit/contract,validator32case vàCLI; đây không thay thế kiểm chứng lab.
V6 chỉ được nghiệm thu giới hạn sau khi có dữ liệu model và đủ mandatory tools.

## Kết quả model thật và bước lab

V5:0/2syntaxpass;v6:2/2syntaxpass. BGP01 đủsyntax/scope/BFpass;
BGP02 BF bắt5router học prefixH2 bịcấm. Chưa fullpass vì chưa lab.
Model/options/seed vàpublicinput ngoài topology giữ nguyên; prompt vàpeer view
đổi đồng thời nên không kết luận riêng tác động của mỗi yếu tố.
[Bảng so sánh](../../results/bgp-peer-v6-20261117/summary.json).
139unit/contract và3ops tests đạt. Giữ defaultv1/primary/staging.

Đã chuẩn bị đủ hai candidate, check hash không quyền đạt. Terminal cần sudo:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python scripts/replay_saved_dev_lab.py run --plan runs/bgp-peer-v6-lab-20261117/plan.json --out runs/bgp-peer-v6-lab-20261117/replay
```

Lệnh không gọi model. Runner giữ khóa, kiểmhash, giữ fail/bấtđồng vàrestore lab.
Không sửa code/prompt trước replay vì plan đãfreeze dependencies. Output mới
không được ghi đè; nếu interrupted, giữ nguyên đểaudit trước khichạytiếp.

## Lab replay đã hoàn tất

BGP01 fullpass;BGP02 failprefix trên5router,lab/BF thống nhất;0env,restorepass.
Config hash khớp candidate model. [Summary](../../results/bgp-peer-v6-20261117/lab-summary.json).
Lệnh replay bên trên là hồ sơ lịch sử đã chạy; không chạy lại output đó.
Sau khi kiểm chứng này, driver repair thêm chọn ca; source hiện khác freeze
cũ nên không dùng plan cũ để resume. BGP02 sửa ở output mới riêng.

## Lượt sửa A2 thứ nhất chưa thành công

BGP02 được gửi5vi phạm prefix,giữinitialprompt/model/options. Model trả
nguyêncandidate,5vi phạm giữnguyên;syntax/scopepass,BFfail. API córesponse
mới vàprompt6507tokens;schema chỉ ràng buộc strings, không khóa config.
[Metric và kết quả](../../results/bgp-peer-v6-20261117/prefix-repair-v1.json).
Một nhánh dev feedbackcontractv2 được thử riêng:chỉ thêm chỉ thị sửa rõràng
vàoJSONfeedback,không đổierrors/initialpayload. Không thay defaultA2.

## Kết quả feedback contract v2

Nhánhv2 vẫn trả nguyên6config và5vi phạm prefix nhưnhánhv1. Đây là hai
repairdiagnostics từ cùnginitialcandidate, không nối thànhround1/round2.
[So sánh](../../results/bgp-peer-v6-20261117/repair-feedback-comparison.json).
Không chọnv2 làmdefault, không cầnlabretry cho candidatefail. Cònmở: cải
thiện liên kết prefix-list/route-map/neighbor trong generation vàrepair; không
sửađápán bằngtay hoặcbỏassertion đểkhép yêu cầu. BGP01 fullpass đãcóbằngchứng.
