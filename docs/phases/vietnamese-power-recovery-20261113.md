# Khôi phục Vietnamese sau mất điện

## Kết quả đã xác nhận — 2026-11-14

Completion đủ 216/216, 35 pass / 178 fail / 3 environment_error; restore static
base sạch pass lúc 07:14:27 UTC+07. Đã đối chiếu 216 identity và từng summary,
đọc 811 round records theo provenance.
[Báo cáo cuối và nguyên nhân](official-vietnamese-evaluation-20261114.md).
Các trạng thái chờ/chưa hoàn tất dưới đây là lịch sử chuẩn bị phục hồi.

Trạng thái 2026-11-13: chuẩn bị xong, chờ sudo Terminal cho root readiness và lab reset.
25/216 trial hợp lệ giữ nguyên, một trial dở chạy lại,190 chưa bắt đầu.

| Method | Giữ | Chạy lại | Chưa bắt đầu |
|---|---:|---:|---:|
| B1 |9|0|63|
| A1 |8|1|63|
| A2 |8|0|64|

Trial chạy lại duy nhất: `evaluation_static_03-A1-2`, thiếu terminal summary và
JSON bị hỏng sau mất điện. Không nối sửa giữa vòng. Không retry terminal fail/env.
Original `runs/evaluation-official-vietnamese-independent-02` giữ nguyên;
manifest freeze02 đúng399hash và controls/index,25trial có12604artifact hashes.
Audit đầy đủ: `runs/vietnamese-power-recovery-20261113-01/audit.json`.

Batfish đã start đúng pin, user realquery pinned venv 20routes pass; Ollama version/
digest pass. Chưa xác nhận root readiness hoặc clean lab sau reboot.
Launcher sẽ query root, reset lab bằng sixdestroy/clean_base, kiểm kết quả,
chạy campaign gate trước model. Không có install/pull hoặc đổi global config.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash runs/vietnamese-power-recovery-20261113-01/run-in-terminal.sh
```

Nhập sudo password trực tiếp Terminal. Output:
`runs/evaluation-official-vietnamese-power-continuation-01/`.
Log riêng mỗi lần: `runs/vietnamese-power-recovery-20261113-01/continuation.*.console.log`;
exit-code bên cạnh log. Readiness/reset: recovery-* trong cùng thư mục chuẩn bị.
Completion: `runs/vietnamese-power-recovery-20261113-01/completion.json`.

Kiểm tiến độ (verify trả exit2 khi chưa đủ):

```bash
python3 runs/vietnamese-power-recovery-20261113-01/continue.py verify
```

Resume khi dừng sạch: chạy lại đúng launcher; skip cả pass/fail/environment_error.
Nếu lại mất điện hoặc có trial/preflight dở, launcher giữ artifact và từ chối;
phải audit và tạo continuation kế tiếp, không xóa thư mục dở hoặc chạy mới toàn bộ.
Nếu API mất kết nối, guard dừng; phục hồi dịch vụ trước resume, giữ summary env.
Chưa tuyên bố hoàn tất: chỉ complete khi đủ216identity duy nhất và restore pass.
Exit1/2 có thể do trial fail/env dù campaign đủ216; đọc completion và restore.

## Sửa lỗi destroy sau reboot

Lần Terminal14:44 root query đã qua; clean_base chặn vì6container đang trỏ
candidate topology0byte trong trialgốc. Containerlab trả0 nhưng không dọn.
Helper local mới chỉ dọn exact inspected IDs sau kiểm ownership và đúng path
file0byte; lưu orphan-plan/commands trong evidence triangle, rồi clean_base
reset/inspect. Không thay frozen source hoặc filegốc. Hai nhánh offline đã kiểm;
root cleanup/reset thật còn chờ chạy lại cùng launcher phía trên.
