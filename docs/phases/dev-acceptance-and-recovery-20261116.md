# Nghiệm thu dev và phục hồi structured — 2026-11-16

Đã hoàn tất kiểm tra batch người dùng chạy và tiếp tục phục hồi việc chấm candidate.
**Chưa sẵn sàng nộp**: còn hạn chế OSPF/eBGP, parser và tái lập lab trên host sạch.

## Kết quả 72 lượt dev

Batch `runs/acceptance-20261114/dev-agents-v3` đủ 8 ca × 3 phương pháp × 3 repeat,
208 lần gọi model. Đã kiểm identity, summary, request/raw/candidate, evidence và
restore pass lúc 00:36:35 ngày 15/11. Source khớp freeze trước chỉnh sửa helper
trong lượt này; không sửa candidate/verdict hoặc staging của người dùng.

| Phương pháp, mẫu số 24 | Pass | Fail | Error | Mean repairs | Mean total s/intent |
| --- | ---: | ---: | ---: | ---: | ---: |
| B1 | 9 | 15 | 0 | 0 | 58.07 |
| A1 PASS/FAIL | 9 | 15 | 0 | 3.125 | 299.69 |
| A2 structured | 12 | 10 | 2 | 2.542 | 333.07 |

| Nhóm, 6 lượt/phương pháp | B1 P/F/E | A1 P/F/E | A2 P/F/E |
| --- | --- | --- | --- |
| Static | 3/3/0 | 3/3/0 | 6/0/0 |
| OSPF | 0/6/0 | 0/6/0 | 0/6/0 |
| eBGP/prefix | 0/6/0 | 0/6/0 | 0/4/2 |
| Path/regression | 6/0/0 | 6/0/0 | 6/0/0 |

24 nhóm case-repeat có request ban đầu B1/A1/A2 giống hệt; B1 đúng một call,
A1/A2 tối đa 5 repair. A1 nhận literal FAIL. Model/seed/context12288/output3072
chung. Token input/output: B1=31698/19263, A1=208302/91182, A2=259145/73411.
Syntax đầu/cuối: B1 và A1 12/24→12/24, A2 12/24→14/24.
Regression lab preserved 6/6 cho mỗi phương pháp, cả sáu đều full pass.

Bootstrap 10.000 mẫu theo ca/nhóm, giữ ba repeat: A2−B1 và A2−A1 cùng
+12.5 điểm%, CI95%[0;25]; A1−B1=0. Chỉ có tám bài toán, không coi 72 lượt là
72 bài toán độc lập hoặc kết luận ưu thế tổng quát từ một ca cải thiện.
[Summary](../../results/dev-acceptance-20261116/summary.json) ·
[Metrics](../../results/dev-acceptance-20261116/metrics/summary.json) ·
[CI](../../results/dev-acceptance-20261116/paired.json).

## Đã chứng minh tự sửa thành full pass

`dev_static_01/A2`: cả ba repeat fail ở vòng0, full pass ở vòng1. Đây là một ca
lặp ba lần. A2 sửa thành công 3/15 lượt ban đầu fail; A1 không sửa thành công.
Mean repairs riêng các lượt A2 thành công là 0.25.

Repeat0 được chọn theo thứ tự đầu tiên, không chọn best-of. R0 đặt next-hop
không liền kề: R1 tới LAN H2 qua10.0.23.1, R2 tới LAN H1 qua10.0.13.1.
Tool báo mất reachability/path. Sau feedback thật, model sửa thành10.0.12.2
và10.0.12.1; R3 cũng sửa đường tới LAN H2. Syntax, scope, Batfish và lab cùng pass.
Đã đối chiếu cấu hình cả hai vòng với raw response và request repair có đúng
assistant output trước/feedback; không thay bằng reference.
[Proof và diff](../../results/dev-acceptance-20261116/repair-demo.json).

```bash
python3 scripts/demo_evidence.py
python3 scripts/demo_evidence.py --method B1
python3 scripts/demo_evidence.py --method A1
```

Đây là replay hồ sơ của lần chạy thật, không phải lần sinh mới trực tiếp.

## Các lỗi còn lại

- OSPF dùng wildcard kiểu Cisco, sau đó sửa thành bare area hoặc network thiếu
  area. FRR thật từ chối, model vẫn lặp lại sai sau feedback.
- BGP sinh lệnh không tồn tại, neighbor trùng IP local, sai/mất peer hoặc policy.
  Diagnostics đã nêu dòng và self-neighbor nhưng model chưa sửa hết.
- Hai error A2 thuộc BGP01 repeats1/2: FRR nhận abbreviation
  `no bgp ebgp-requires`, Batfish không nhận, kèm 17 bất đồng thuộc tính.
  Giữ error, không bỏ warning hoặc coi syntax pass là intent pass.

## Đã phục hồi việc chấm 85 endpoint lỗi structured

Health check hiện tại phát hiện Batfish stopped và chặn trước khi chấm. Đã
start đúng container đã pin, kiểm version/initIssues/routes thật; giữ lần lỗi
và output mới riêng. Ollama cũng đã được start từ binary local0.40.16, digest
model khớp, không pull/download và không gọi generation mới.

Trước query đã kiểm candidate hash, raw response, frozen config thực nạp lab,
image pin, oracle/topology và evidence có đủ coverage. Chỉ truy vấn Batfish mới,
dùng lại observation lab đúng cấu hình đã lưu. Không tuyên bố chạy lab mới.
Nhóm76 là toàn bộ danh sách service-loss cũ; nhóm9 là tất cả error ngoài nhóm
đó, xác định trước khi chấm, không chọn theo kết quả.

| Candidate endpoints, tách khỏi primary | Pass | Fail | Error | Hoàn tất |
| --- | ---: | ---: | ---: | ---: |
| Service-loss | 27 | 48 | 1 | 76/76 |
| Nonservice | 0 | 3 | 6 | 9/9 |
| Tổng | 27 | 51 | 7 | 85/85 |

Bảy error còn lại: ba slash32 next-hop parser, bốn `no bgp deterministic-med`
parser. Ba bất đồng BGP03 cũ nay fail theo v3; không còn bất đồng property ở
ba endpoint đó. Primary structured vẫn 27pass/140fail/85env/36unsupported,
Vietnamese216 vẫn nguyên trạng; endpoint mới không thay nhãn primary.

Nhóm76 theo phương pháp: B0=18pass; B1=3pass/15fail; A1=3pass/15fail;
A2=3pass/18fail/1error.195 repair chưa sinh của nhóm76 vẫn chưa sinh:
30 budget thuộc endpoint nay pass,162 thuộc fail,3 thuộc error. Nhóm9 còn33
budget chưa sinh. Không coi failure giữa chừng là đã chạy đủ5repair, không
bù token/time giả cho tổng228 repair chưa sinh.

Sensitivity B0/B1 one-shot trên coverage12/24ca đã khóa: B0=36/36pass,
B1=6pass/30fail; delta−83.33 điểm%, CI95%[−100;−58.33], bootstrap theo ca.
Ghép static primary không đổi với path endpoint re-evaluation, công khai nguồn;
không phải mẫu độc lập mới, không áp số liệu này cho full agent trajectory.
[Recovery76](../../results/structured-saved-recovery-20261116/summary.json) ·
[B0/B1 sensitivity](../../results/structured-saved-recovery-20261116/b0-b1-common-sensitivity.json).

## Code, kiểm chứng và bước tiếp theo

Reporter đã bỏ đường dẫn evaluation hardcode, lookup đúng split dev; CI không
còn ghi nhãn24ca cho8dev. CLI hỗ trợ context-window theo run, ghi trong manifest,
không thay global settings. Recovery lưu summary kể cả preflight lỗi và chặn
input/code drift trước tools.130 unit/contract tests, validator32ca và CLI đạt
trong source copy sạch không có .git/runs/models/references.

V4 có positive grammar/explicit policy nhưng pilot cũ có regression static/path.
Đã chuẩn bị đối chứng72lượt trên đúng8dev, settings/cases khớp v1; chỉ thay
initial system prompt cho cả ba phương pháp. Phần không sudo đã thử, chưa sinh
model. Chạy Terminal riêng khi không có runner khác:

```bash
bash scripts/run_dev_v4_control.sh
```

So kết quả từng nhóm, giữ cả v1/v4; chưa đổi mặc định hoặc chạy lại24eval đã xem.
Các launcher/freeze cũ giữ làm lịch sử; source helper mới không cho phép sửa
manifest cũ để resume một batch đã hoàn tất.

## Sáu đầu việc

| Đầu việc | Đã thực hiện thêm | Còn thiếu |
| --- | --- | --- |
|1. BGP/verifier|Đọc full dev batch, regrade85endpoint|Parser coverage và BGP generation chưa đạt|
|2. Survey|Giữ VI–EN8calls đã đo;6–8B là mở rộng|Full lab nếu kết luận intent success|
|3. Dev/demo|72/72 hoàn tất; một ca tự sửa full pass ở ba repeat|OSPF/BGP generation, đối chứngv4, demo trực tiếp nếu yêu cầu|
|4. Freeze/eval|85/85 endpoint re-evaluation riêng, primary giữ nguyên|Không nội suy/resume228repair chưa sinh|
|5. Metrics|Dev metrics/CI và B0/B1 sensitivity phần chung|Không có số đo cho vòng chưa sinh|
|6. Bộ nộp|README,8trang,slides,demo,source checks cập nhật|Fresh-host lab, review trình bày, video hoặc demo trực tiếp|
