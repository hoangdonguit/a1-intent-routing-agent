> Vòng2BGP02 đãchạy,vẫnfail vàtạoASNregression. Lệnh vòng2 bên dưới là
> lịch sử,không chạy lại. [Batch vòng3–5 đã chuẩn bị](bgp-round2-review-and-finish-budget-20261117.md).

# BGP01 tự sửa đến full pass; BGP02 tiếp tục vòng2

Ngày nghiệm thu: 2026-11-17. Đây là hai ca dev diagnostic, không phải full
B1/A1/A2 campaign hoặc holdout độc lập.

| Ca | Trước sửa | Sau model sửa và full replay | Bất đồng |
| --- | --- | --- | --- |
| BGP01 | Syntax fail v9 | Syntax/scope/lab/Batfish pass | 0 |
| BGP02 | Syntax fail v9 | Syntax/scope pass; lab/Batfish fail5prefixH2 | 0 |

Replay đủ hai candidate, không gọi model lại; restore pass. Cấu hình lab khớp
hash output model. [Lab summary](../../results/bgp-context-repair-20261117/lab-summary.json).

## Proof BGP01

[Proof103file](../../results/bgp-context-repair-20261117/repair-demo.json) kiểm:
raw/config byte-for-byte; initial request/model/options không đổi; feedback
thật có context hint; assistant trước sửa là output v9 gốc; full report đủ
bốn tool pass. Không có counterfactual copy được tính là model output.
Source freeze khớp tại audit trước khi thêm demo helper và code tiếp tục vòng2.

Hai model calls của ca này:11163input/4244outputtokens,795.55giâyHTTP sinh.
Không tính số này là toàn bộ chi phí nghiên cứu/tuning hoặc wall-clock có chờ
Terminal; thời gian tool và raw metrics lưu riêng. Một ca không chứng minh
hiệu quả tổng quát; giữ đầy đủ BGP02 fail và các phiên bản âm tính.

```bash
python3 scripts/demo_bgp_evidence.py
```

Replay evidence, không generation hoặc lab. Script kiểm hash trước khi hiển thị
và từ chối initial pass hoặc thiếu tool pass. Cần raw artifact archive tại các
path đã ghi; source-only package không chứa raw runs theo quy định repo.

## Vòng sửa2 chỉ cho BGP02

BGP02 không có export deny/filter, nên R1/R2/R3/R5/R6 học prefixH2. Lỗi lab/BF
cùng thống nhất, không phải environment error. Tiếp tục từ candidate model đã
sửa syntax, không quay về initial sai cú pháp và không sinh lại BGP01 đã pass.

Driver giữ initial system/user từ v9, latest assistant từ model round1 và lỗi
prefix thật từ lab; không giữ toàn bộ lịch sử hội thoại. Repair index tăng từ1
lên2, giới hạn tối đa5 sau initial. Settings lấy từ ancestry có hash, không tự
quay về defaults. Đây là continuation diagnostic dev riêng, không sửa raw
records cũ, không tăng mẫu số evaluation hay coi là một thử nghiệm độc lập mới.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_bgp_policy_round2.sh
```

Không sudo/lab, chỉ một model call cho BGP02. Phần `--check` đã đạt. Output mới
ở `runs/bgp-policy-round2-20261117/generation/summary.json`,log trong thư mụccha.
Giữ mọi kết quả; không chạy lại launcher/plan cũ sau đổi source. Khi candidate
đạt offline, chuẩn bị plan lab mới và chỉ fullpass khi đủ mandatory tools.
