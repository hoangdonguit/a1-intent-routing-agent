# Vietnamese độc lập — 2026-11-13

Theo quyết định người dùng, structured và Vietnamese là hai campaign độc lập.
Thay gate “structured không còn environment_error” bằng readiness riêng Vietnamese:
nguồn/dataset/oracle/reference/prompt/model/settings khớp freeze, controls hợp lệ,
không runner khác/lock khả dụng, root real-query Batfish trên pinned interpreter/
endpoint đạt, Ollama metadata/digest/template đạt trước generation. Không thay grader,
oracle, combiner, parser coverage hoặc nhãn disagreement/environment_error.

Freeze cuối: `runs/evaluation-vietnamese-freeze-20261113-02/freeze.json`;
parent: operational-freeze-20261112-02. Delta/hash đầy đủ tại
`results/vietnamese-independent-20261113/freeze-review.json`.
Bổ sung helper operational, không sửa runner/guard/grader. Freeze preparation-01
và output independent-01 chỉ có manifest, 0 summary; giữ nguyên, không chạy.
Manifest thực thi mới: `runs/evaluation-official-vietnamese-independent-02/manifest.json`.
Các trường thí nghiệm ngoài source hashes bằng parent: 24 ca × 3 repeat × B1/A1/A2
=216, prompt v1, Qwen digest pin, output2048/context8192, tối đa5repair.

Controls cũ tái sử dụng: 24reference pass và fault assertions đủ24case.
Kiểm hash protected/grader/lab; các public eBGP thay đổi đã được parity audit
khóa với `no_live_controls_required=true` và evaluator-relevant invariance.
Live guard review tiếp tục khớp source startup/resume/API-loss; không chạy lại
controls chỉ vì thêm helper. Không sửa bằng chứng lịch sử.

Trạng thái hiện tại: **PENDING_ROOT_PREFLIGHT**, 0/216, 0model calls.
`sudo -n` yêu cầu mật khẩu; real-query hiện tại đúng root chưa thực thi.
Không suy readiness từ root query lịch sử. Kiểm ps không runner khác, lock khả dụng.
91unit/contract +3campaign contract đạt; validator32case, compile, bash-n và
`git diff --check` đạt. Đây không phải full live campaign hoặc live stop test.

## Chạy và tiếp tục

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash runs/evaluation-vietnamese-freeze-20261113-02/run-in-terminal.sh
```

Launcher sudo một lần, đúng interpreter và session Git config như launcher live
đã kiểm; từng lần tạo console log mới ở
`runs/evaluation-official-vietnamese-independent-02.<timestamp>.console.log`
và `.exit-code.txt`. Output ở `runs/evaluation-official-vietnamese-independent-02/`.
Preflight ở freeze02/preflight-*/; fail đầu tiên ghi decision BLOCKED, không gọi
model. Sau preflight pass mới vào runner. Không tự restart Batfish hoặc retry trial.

Resume: chạy lại đúng block trên, luôn kiểm manifest byte/hash tương ứng và
`--resume`; giữ mọi summary kể cả env. API outage dừng theo guard sau summary,
restore trong finally; không thử lại kết quả bất lợi. Nếu có thư mục trial chưa
summary, runner từ chối tiếp tục: giữ artifact, cần review riêng, không xóa/retry.

Dừng có kiểm soát: từ Terminal khác tìm đúng **PID Python cha**:

```bash
pgrep -af '^/home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent/runs/batfish-venv/bin/python scripts/vietnamese_campaign.py run$'
```

Gửi `sudo kill -INT PID` với PID vừa kiểm. Handler đánh dấu dừng, hoàn tất trial
hiện tại, dừng trước query/generation trial kế và chạy finally restore.
Không gửi Ctrl-C cho cả process group vì child evaluator cũng nhận signal.
Handler/boundary đã rà code; chưa kiểm stop live trên campaign mới. Các startup/
resume/API-loss guards có live evidence riêng tại guard-live-review.json.
Không dùng kill -9. Chờ exit/restore trước resume.

Sau mỗi launcher, verify kiểm identity case/method/repeat, đếm summary và restore;
chỉ hoàn tất khi216identity hợp lệ và restore pass. Completion ở freeze02/completion.json.
Restore chưa chạy trong preparation vì không chạm lab.

## Hai bảng riêng

Structured primary giữ288trial, manifest/raw/summary gốc nguyên trạng:

| Method | Hoàn tất/mẫu số | Pass | Fail | Unsupported | Environment error |
|---|---:|---:|---:|---:|---:|
| B0 |72/72|18|0|36|18|
| B1 |72/72|3|51|0|18|
| A1 |72/72|3|51|0|18|
| A2 |72/72|3|38|0|31|

Vietnamese mới chưa chạy; không đưa pending vào fail/env:

| Method | Hoàn tất/mẫu số | Pass | Fail | Environment error |
|---|---:|---:|---:|---:|
| B1 |0/72|0|0|0|
| A1 |0/72|0|0|0|
| A2 |0/72|0|0|0|

Phục hồi76structured vẫn là bước riêng, chưa thực thi regrade hoặc whole-agent
rerun; không chạy lại288. Xem recovery-plan và quyết định trong evaluator-resolution.
Danh sách dự kiến commit code/kết quả ở results/vietnamese-independent-20261113/;
raw runs/freeze/manifest local không đưa Git. Không thay index/commit/push.
