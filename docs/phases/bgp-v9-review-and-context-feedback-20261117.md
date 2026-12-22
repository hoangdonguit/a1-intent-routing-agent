# V9: lỗi context FRR và feedback đã kiểm chứng

Ngày ghi nhận: 2026-11-17. Không có model generation mới trong bước chẩn đoán.

## Kết quả model v9

Hai ca đều candidate fail tại parser FRR, không phải environment error. Cả12
router configs đặt `neighbor ... remote-as ...` sau khi vào IPv4 address-family.
FRR báo lỗi ở `exit-address-family`. Hai response kết thúc `stop`, output2131/
1848 nhỏ hơn budget3072; không có bằng chứng bị cắt output haytimeout.

BGP02 còn không có prefix-list BLOCKED hoặc SEND deny10, nên ngay cả khi sửa
syntax vẫn chưa thực hiện export ban. Syntax gate dừng trước BF/lab đúng thiết kế.

## Counterfactual chỉ để xác định nguyên nhân

Bản sao riêng chỉ di chuyển các dòng remote-as hiện có lên trước address-family:

| Ca | Candidate gốc | Bản sao chẩn đoán |
| --- | --- | --- |
| BGP01 | Syntax fail | Syntax/scope/BF pass; chưa lab |
| BGP02 | Syntax fail | Syntax/scope pass; BF bắt5prefixH2 bị leak |

[Evidence](../../results/bgp-context-order-20261117/counterfactual-summary.json).
Không sửa candidate gốc, không tính bản sao là model output, repair success hay
fullpass. Bản sao không dùng oracle/reference để chọn giá trị cấu hình.

## Thay đổi feedback

`frr_diagnostics` thêm `bgp_context_hint` phiên bảnv1 khi và chỉ khi FRR thật
báo exit-address-family và candidate có remote-as sau AF trước dòng lỗi. Hint
chứa vị trí AF, dòng remote-as và giải thích context. Không đổi tiêu chí chấm;
không giả rằng riêng lệnh exit-address-family không được FRR hỗ trợ.

Original candidates đã được chạy lại tool trong thư mục feedback riêng. Manifest
feedback khóa source hash, candidate hash và evidence; launcher chỉ dùng feedback
cho chính candidate đó. DefaultA2/prompt vàrawruns cũ giữ nguyên.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_context_repair.sh
```

Không sudo; hai nhánh dev sửa một lần từ v9, cùng initialprompt/model/options.
Không phải continuation benchmark chính thức hoặc vòng tiếp của v8. Không gửi
counterfactual configs cho model. `--check` đã thử không generation. Output:
`runs/bgp-context-repair-20261117/generation/summary.json`,log ở thư mụccha.
Không chạy lab cho candidatefail; qua offline vẫn cần lab trước fullpass.

## Vì sao không chọn một phiên bản chỉ theo vài ca

[Inventoryv6–v9](../../results/bgp-context-order-20261117/v6-v9-inventory.json)
giữ từng phiên bản và phiên bản verifier. V6 đã có lab1P/1F;v7BFfail cảhai;
v8lab cóbấtđồng vàdừng trước ca2;v9syntaxfail cảhai. Không gộp hoặc lấy
best-of,không suy repair hiệu quả từ manual diagnostic copy. Recipe cuối vẫn
cần đo trên đủ8dev với B1/A1/A2 công bằng trước khi freeze/re-evaluation.
