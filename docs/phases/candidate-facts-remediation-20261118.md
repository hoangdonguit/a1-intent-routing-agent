# Khắc phục bằng dữ kiện cấu hình và topology — 2026-11-18

Giữ nguyên batch task-aware72:45P/23F/4E. Hướng mới là chẩn đoán phản hồi, không đổi oracle hoặc bỏ assertion.

Đã thêm `candidate_facts.py`: đọc literal static next-hop, prefix-list/route-map/attachments và network statements từ chính candidate; liệt kê subnet interface từ topology công khai. Không sinh route/đáp án, không chấm pass/fail. Next-hop ngoài mạng trực tiếp chỉ là dữ kiện cần kiểm tra recursive resolution, không tự kết luận sai.

Probe giới hạn hai lần gọi: static01 từ A2repeat0round0 và BGP02 từ A2repeat0round1. Giữ request đầu/model/options; đổi duy nhất feedback diagnostic bằng dữ kiện candidate công khai và chỉ dẫn sửa. Đây là diagnostic mới, không phải lần sửa thứ6 của trajectory cũ hoặc A2 chuẩn. Context được đếm chính xác, raw output và candidate phải trùng byte. Lượt đầu static đã sửa R1 nhưng R2 còn sai, BFfail; giữ kết quả âm tính.

Continuation dùng cùng feedback diagnostic, tối đa repair index5 (static còn4calls, BGP02 còn3); dừng khi không cònfail hoặc candidate không đổi. Không retry nếu công cụ lỗi. Kết quả nằm riêng `runs/candidate-facts-probe-20261118` và `runs/candidate-facts-continuation-20261118`.

BGP01: audit fileparseWarning/initIssues đều rỗng; có lỗi prefix hai bên cùng phát hiện và hai thuộc tính bất đồng. Chưa đủ căn cứ sửa adapter. [Audit](../../results/candidate-facts-remediation-20261118/bgp01-disagreement-audit.json). Không thaygrader/version khi chưa có calibration chứng minh.

Lab acceptance tách riêng: 4control đúng/lỗi gieo của static01 vàBGP02; 2endpoint model theo thứ tự sinh; cuối cùng nguyên candidate BGP01 tranh chấp. Control phải pass/assert target ở cả BF/lab trước; endpoint không chọn best-of. Các lỗi môi trường và bất đồng giữ nguyên, finalrestore luôn ghi lại. Không đưa control/reference vào modelpayload.

166unit/contract tests đạt. Việc syntax+BF đạt chỉ là offline gate; fullpass cần kết quả Terminal lab thật. Phiên làm việc không có mật khẩu sudo (`sudo -n true` trả password required), nên bước đó cần người dùng chạy Terminal riêng sau prepare/check thành công.

## Kết quả chốt và lệnh lab

Đã chạy10model calls thật trong4probe tách biệt; không chạy thêm model để chọn best-of trong cùng trajectory:

- Candidate facts:2calls; continuation3calls; static vàBGP02 vẫnfail, dừng khi lặp cấu hình.
- Literal edits:2calls; static edit không sửa đúng vi phạm;BGP02 bị tool từ chối vì substring không khớp duy nhất. Không áp patch lỗi. Đây là kết quả âm tính, không phải một cách sửa đã nghiệm thu.
- Static endpoint view:3calls. Static01initial,static01saved-errorrepair,static02initial đều syntax/scope/BFpass. Trạng thái tổng vẫnenvironment_error với gate lab_not_run, chưafullpass. Hai initial chỉ thay biểu diễn topology công khai thành physical_links_by_router; model/options/systemprompt/intent/baseconfigs giữ nguyên so với control thực tế. Control static01fail,static02pass. Repair cũng thay biểu diễn publicinput nên chưa là đối chứng A2 chuẩn.

Tổng hợp/token/hash: [summary](../../results/candidate-facts-remediation-20261118/summary.json).168unit/contracttests đạt; source-only package/benchmark/CLI đạt. Không sửagrader/adapter; staging giữ nguyên. Muốn dùng endpointview cho so sánh chính thức cần khóa recipe mới và chạy đủdev với cùng initialrequest giữaB1/A1/A2; chưa thay method mặc định.

Đã prepare/check8entries: reference+fault độc lập static01/BGP01, cả3static modelcandidates theo danh sách khóa trước, cuối cùng nguyên BGP01disputedcandidate. Không chọn một cấu hình thuận lợi trong ba lượt. Control phải đạt trước khi nghiệm thu model. Workflow exit0 chỉ nói đã chạy xong; cần đọc từng verdict và bất đồng. Không có modelgeneration tronglệnh sau:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python ops/run_routing_remediation_lab.py run
```

Output:`runs/routing-remediation-lab-20261118/replay/summary.json`. Không chạy lại nếu output đã tồn tại. Chỉ giữ route/Wi-Fi ổn định trong lúc kiểm chứng; không tắt assertion khi route đổi. Lệnh luôn cố restore6router/triangle và ghi exitcode.

Còn mở: full lab cho3staticcandidates; nguyên nhân bất đồngBGP01; khả năng sửa policyBGP02; benchmark8dev đủ3repeat sau khi chọnversion; re-evaluation tách biệt và nghiệm thu môi trường sạch. Chưa sẵn sàng nộp.

## Sửa lỗi health check tự tranh khóa — 2026-11-18

Lượt lab bị chặn trước candidate đầu tiên: controller giữexperiment.lock rồi child batfish_health --start tự xin cùng khóa. Đây là lỗi orchestration, không phải model/lab verdict hoặc bằng chứng có runner khác.0candidate/0modelcall; restore2/2exit0. Đã đổi sang --query không xin khóa dưới parentlock; không bỏ khóa và không tắt kiểm chứng. Fixture dùng subprocess/flock tái hiện trước/sau và queryBatfish thật dưới parentlock đều đạt.168core+13ops tests đạt.

Giữ nguyên run/plan lỗi. Recovery02 giữ cả8entries/candidate/grader, chỉ cập nhật hash controller kèm incident provenance. Prepare/check đạt. Cần nghiệm thu lab thật:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python ops/run_routing_remediation_lab.py run --out runs/routing-remediation-lab-20261118-02
```

[Audit/test/evidence](../../results/remediation-lock-fix-20261118/summary.json). Không dùng lại thư mục replay cũ hoặc xóa lockfile để vượt khóa.

## Recovery02 đã hoàn tất

3staticcandidate fullpass và4controls đạt;BGP01còn2disagreements. Không chạy lại lệnh phía trên. [Báo cáo nghiệm thu](routing-remediation-completed-20261118.md).
