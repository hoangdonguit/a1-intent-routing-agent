> Lab đã hoàn tất: BGP01 fullpass, BGP02 failprefix,0bấtđồng,restorepass.
> Lệnh lab bên dưới là hồ sơ đã chạy,không chạy lại sau đổi source.
> [Proof và bước tiếp](bgp-context-repair-fullpass-20261117.md).

# Agent sửa context BGP: kết quả đã quan sát

Ngày ghi nhận: 2026-11-17. Hai ca dev v9, một lượt sửa mỗi ca bằng feedback FRR
có context hint; giữ initial prompt/input/model/options. Không phải benchmark
chính thức hoặc vòng tiếp của v8.

| Ca | Trước sửa | Sau sửa: syntax | Sau sửa: Batfish | Nghiệm thu |
| --- | --- | --- | --- | --- |
| BGP01 | Parser fail | Pass | Pass | Chờ lab |
| BGP02 | Parser fail | Pass | Fail: leak prefix H2 ở5router | Chưa đạt policy |

Đã xác minh raw response khớp từng config byte-for-byte, config hash khớp record,
source freeze không drift, initial request/options bằng nguồn v9 và assistant
trước sửa là response model gốc. Không gửi counterfactual config cho model.
Đây là sửa syntax thật trên2ca; chưa tính BGP01 fullpass khi chưa có lab.

[Metric và proof](../../results/bgp-context-repair-20261117/summary.json).
HTTP sinh repair:573/489giây,không vượt context. Không retry model hoặc đổi
verdict cũ. BGP02 còn SEND permit20 mà không có deny/filter, nên xuất H2 ra peer.
BGP01 có thêm network cho transit links ngoài hướng dẫn prompt; kiểm intent
vẫn theo oracle đã khóa, không thêm assertion sau khi thấy output.

## Bước lab đã chuẩn bị

Đủ hai candidate đã được khóa hash, giữ cả ca dự đoán fail để đối chiếu lab/BF.
Lệnh không sinh model và có restore sau replay. Phần check không quyền đã đạt:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python scripts/replay_saved_dev_lab.py run --plan runs/bgp-context-repair-lab-20261117/plan.json --out runs/bgp-context-repair-lab-20261117/replay
```

Không chạy plan v8 hoặc generation launcher đã có output. Nếu environment_error
hoặc bất đồng thì giữ nguyên và dừng trước ca tiếp; xem stop-reason.json. Chỉ
sau lab đủ mandatory checks mới chốt BGP01 fail→feedback→model repair→fullpass.
