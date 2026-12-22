# Demo tự sửa từ bằng chứng thật

Đã quan sát `dev_static_01/A2` fail ở vòng0 → tool feedback → model sửa →
syntax/Batfish/lab cùng pass ở vòng1, trong cả ba repeat. Đây là một ca,
không ba bài toán độc lập. [Proof và diff](../../results/dev-acceptance-20261116/repair-demo.json).

Chạy tại repo, không cần sudo hoặc model đang chạy để replay:

```bash
python3 scripts/demo_evidence.py
python3 scripts/demo_evidence.py --method B1
python3 scripts/demo_evidence.py --method A1
```

1. Giới thiệu cùng input/model/prompt/settings, B1 chỉ một lần sinh.
2. Mở record/raw-response/candidate vòng0 theo đường dẫn được in: next-hop sai,
   reachability và path đều bị tool phát hiện.
3. Đọc feedback trong proof/request vòng1; đối chiếu cấu hình model sửa với raw.
4. Hiển thị diff và kết quả bốn report: syntax, scope, Batfish và lab đều pass.
5. Công bố toàn bộ batch: B1=9/24pass, A1=9/24, A2=12/24; hai error BGP giữ nguyên.

Đây là replay hồ sơ đã chạy thật, không phải video hoặc generation trực tiếp mới.
Nếu demo mới trên lab, dùng runner với output mới và readiness đã kiểm; không
sửa candidate bằng reference để tạo một lượt pass. Đối chứng v4 đã hoàn tất72/72; không chạy lại launcher đã đóng băng sau đổi source.
Khảo sát Việt–Anh đã được replay đủ8candidate;VI/EN mỗi1P/3F/0E.

Kết quả OSPF/eBGP còn yếu, không lấy demo static để tuyên bố hỗ trợ tốt mọi intent.

## BGP: model đã sửa từ lỗi cú pháp đến full pass

`dev_ebgp_prefix_01` v9 ban đầu fail parser. Feedback FRR bổ sung context hint;
model sửa đúng vị trí remote-as. Candidate sửa đã qua syntax, scope, Batfish và
lab, không bất đồng; restore pass. Raw/config và initial settings đã đối chiếu.

```bash
python3 scripts/demo_bgp_evidence.py
```

Lệnh kiểm103hash evidence rồi hiện các bước vàdiffR1;không gọi model hoặc lab.
Cần giữ raw artifact archive tại các path trongproof. Đây là một ca dev, một
lượt sửa, không làvideo/live demo mới hoặc fullB1/A1/A2 benchmark.
[Proof](../../results/bgp-context-repair-20261117/repair-demo.json).

Ca BGP02 vẫn fail leakH2 trên5router,lab/BF thống nhất;không ẩn kết quả âm.
[Lệnh vòng sửa2 riêng](../phases/bgp-context-repair-fullpass-20261117.md).

## Bằng chứng static endpointview18/11

[Audit/diff/raw provenance](../../results/routing-remediation-completed-20261118/audit.json):3candidate/2ca fullpass, gồm saved-errorrepair; không cómanualconfig rewrite. Publicrepresentation thay đổi nên không trình bày là A2benchmark cùng initialrequest.4controls đạt; BGP01khác còn2bất đồng và lỗi prefix đồng thuận.
