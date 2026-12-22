# Đánh giá structured chính thức — 2026-11-12

Trạng thái: **structured đủ lượt; chuyển Vietnamese BLOCKED bởi evaluator**.
Báo cáo dùng primary artifacts nguyên trạng; không đổi nhãn, retry, gọi model,
khởi động container hay sửa code thực nghiệm. Không commit/push hoặc đổi index.

## Toàn vẹn và nguồn kết quả

Run hợp nhất: `runs/evaluation-official-structured-continuation-02/`.
Manifest bằng toàn bộ frozen manifest tại
`runs/evaluation-peering-parity-20261112-01/structured-manifest/manifest.json`.
391 file trong manifest và toàn bộ snapshot freeze khớp byte/hash hiện tại;
Git index SHA256 khớp freeze. Prompt v1, output2048/context8192, repair budget5,
repeat3, model/settings/evidence paths giữ nguyên. Freeze decision READY là quyết
định readiness trước chạy, không chứng minh dịch vụ hiện còn hoạt động.

Đủ24 ca ×4 method ×3 repeat =288 unique trial directories và288 results rows:
191 summary từ `evaluation-official-structured-03`,64 từ `continuation-01`,33
mới từ `continuation-02`;255 symlink đã resolve. Không thiếu/trùng key,
symlink hỏng, summary lệch results, round record thiếu, evidence được trỏ từ
checks bị mất, token cumulative lệch tổng metrics của record, hoặc terminal
record lệch trạng thái summary. Không có summary cấp run; `summary.json` ở từng
trial mới là nguồn đối chiếu với `results.json`, không tự tạo summary gốc.

Hai trajectory dở từng được restart theo continuation metadata:
`evaluation_ebgp_prefix_04-A2-2` trong structured-03 và
`evaluation_path_regression_04-A2-0` trong continuation-01. Artifact dở được giữ,
không coi là repeat thứ tư hoặc kết quả hoàn tất trùng. Bảng primary chỉ chứa
summary hoàn tất được liên kết, không chọn kết quả tốt hơn. Tổng token/thời gian
bên dưới thuộc các primary trajectory hoàn tất; không bao gồm chi phí phần dở,
ngừng máy và khoảng nghỉ giữa run. Không dùng tổng này như wall-clock toàn chiến dịch.

Không thấy tiến trình benchmark/evaluator/official launcher hiện chạy trong
kiểm tra chỉ đọc lúc20:25+07. Evidence runtime:
`runs/evaluation-structured-review-20261112-01/runtime-readonly.json`.

## Restore thuộc lần vừa kết thúc

Record cuối `evaluation_path_regression_06-A2-2/round-0/record.json` ghi lúc
17:41:10.181+07, sau đó:

- Sixrouter: `runs/sixrouter/evidence/20261112T174110-221667+0700-six-destroy/`;
  summary pass17:41:10.745,2/2 lệnh exit0.
- Triangle3: `runs/triangle3/evidence/20261112T174110-796882+0700-benchmark-experiment-final-restore/`;
  summary pass17:41:27.209,89/89 lệnh exit0; source_files_unchanged=true.
- `restore.json` trong chính continuation-02 trỏ triangle evidence trên, ghi
  17:41:27.209; results ghi17:41:27.246. Thứ tự khớp finally ở
  `scripts/run_benchmark.py`: six destroy → clean triangle → save restore/results.

Đây là đối chiếu pointer, thời điểm, nội dung và command artifacts; không dùng
restore lịch sử của controls/parent làm bằng chứng cho run cuối. Six/triangle
restore là bằng chứng lifecycle, không thay kiểm chứng intent. Chi tiết/hash:
[restore-provenance.json](../../results/official-structured-20261112/restore-provenance.json).

## Kết quả primary và mẫu số

Syntax ở bảng là số trajectory **từng có toàn report syntax_checker pass** / số
trial dự kiến, không phải JSON parse hay riêng vtysh. NR/unsupported không là
syntax pass. Tỉ lệ toàn ca = verified pass/planned; env không được gọi là fail model.

| Method | Planned | Pass | Fail candidate | Unsupported | Env | Từng vượt syntax | Đạt toàn ca | Pass/scoreable |
|---|---:|---:|---:|---:|---:|---|---|---|
| B0 |72|18|0|36|18|36/72 (50%)|18/72 (25%)|18/18 (100%)|
| B1 |72|3|51|0|18|37/72 (51,39%)|3/72 (4,17%)|3/54 (5,56%)|
| A1 |72|3|51|0|18|36/72 (50%)|3/72 (4,17%)|3/54 (5,56%)|
| A2 |72|3|38|0|31|46/72 (63,89%)|3/72 (4,17%)|3/41 (7,32%)|
| Tổng |288|27|140|36|85|155/288 (53,82%)|27/288 (9,38%)|27/167 (16,17%)|

Tổng gộp chỉ là inventory, không là phép so sánh B0 với Qwen vì coverage khác.
Mỗi ô nhóm có mẫu số18=6 ca×3 repeat:

| Nhóm | Method | Pass | Fail | Unsupported | Env | Từng vượt syntax /18 | Đạt toàn ca /18 |
|---|---|---:|---:|---:|---:|---:|---:|
| static |B0|18|0|0|0|18|18|
| static |B1|3|15|0|0|18|3|
| static |A1|3|15|0|0|18|3|
| static |A2|3|12|0|3|18|3|
| ospf |B0|0|0|18|0|0|0|
| ospf |B1|0|18|0|0|0|0|
| ospf |A1|0|18|0|0|0|0|
| ospf |A2|0|18|0|0|0|0|
| ebgp_prefix |B0|0|0|18|0|0|0|
| ebgp_prefix |B1|0|18|0|0|1|0|
| ebgp_prefix |A1|0|18|0|0|0|0|
| ebgp_prefix |A2|0|8|0|10|10|0|
| path_regression |B0|0|0|0|18|18|0|
| path_regression |B1|0|0|0|18|18|0|
| path_regression |A1|0|0|0|18|18|0|
| path_regression |A2|0|0|0|18|18|0|

Tỉ lệ vòng full syntax: B1 37/72=51,39%; A1 111/327=33,94%;
A2 112/279=40,14%. B0 36/36 evaluated outputs đạt syntax;36 unsupported không
có candidate/evaluation. Đây là các vòng tương quan trong trajectory, không là
mẫu độc lập. Cột nhóm có cả số đếm và mẫu số trong
[counts.csv](../../results/official-structured-20261112/counts.csv).

B0 SyNET coverage đã chốt:12/24 ca,36/72 trial thuộc static/path_regression;
OSPF/eBGP36/72 unsupported. Trên đúng tập chung12 ca×3=36/method:
B0 pass18/env18, B1 pass3/fail15/env18, A1 tương tự B1,
A2 pass3/fail12/env21. Tỉ lệ xác minh:50%;8,33%;8,33%;8,33% tương ứng.
Không thu hẹp tập chung theo solver success. Paired-scoreable với B0 thực tế:
B1/A1 6ca/18trial; A2 5ca/15trial, toàn bộ thuộc static. Không suy B0 đạt 100%
trên path: cả18 lượt path của B0 thiếu Batfish.

## Số lần sửa, lỗi đầu tiên, chi phí

| Method | Generation calls | repair_count distribution (trial) | Input/output token thực | LLM s | Tool verifier s | Tổng trial s |
|---|---:|---|---|---:|---:|---:|
| B0 |N/A|N/A|N/A|N/A|799,06 (36/72 đo)|820,75 (72/72)|
| B1 |72|0:72|100893 /59542|3542,65|1072,70|4639,27|
| A1 |327|0:21;5:51|708015 /297153|21455,88|2853,76|24362,00|
| A2 |279|0:21;1:9;2:4;5:38|667402 /226801|17006,56|3700,19|20800,50|

Qwen đo đủ72/72 trial/method, token cumulative đã so với từng record. B0 solver
15,63s/36 measured trial, không gán token=0. B0 unsupported không chạy solver.
Tổng Qwen678 generation, không có fail→pass ở A1/A2: cả ba method chỉ pass
`evaluation_static_01` ở repeat0/1/2 ngay lần đầu. Repairs tiêu tốn tài nguyên
nhưng không thêm verified pass trong primary campaign này. Env làm nhiều
trajectory dừng sớm nên không suy hiệu quả sửa đầy đủ cho những trajectory đó.

Lỗi đầu của B1/A1/A2 (mẫu số72 mỗi method):

| Loại lỗi đầu | B1 | A1 | A2 |
|---|---:|---:|---:|
| FRR vtysh_parser |28|27|27|
| FRR daemon_load |2|3|3|
| Output parser/model_output |5|6|6|
| Lab intent.reachability |21|21|21|
| Lab intent.path |9|9|9|
| Lab bgp_ipv4_activation |1|0|0|
| Batfish connection/refused đầu tiên |3|3|3|
| Không lỗi (pass ngay) |3|3|3|

Đây là lỗi đầu theo thứ tự checks của **vòng đầu có lỗi**, không thay bằng lỗi
cuối. Một terminal env thường có violation lab xuất hiện trước; vì vậy cột lỗi
đầu không phải inventory nguyên nhân env. Chi tiết từng router/property/evidence,
token/time/repair ở [trials.csv](../../results/official-structured-20261112/trials.csv).
Median và tổng theo từng nhóm ở [aggregates.json](../../results/official-structured-20261112/aggregates.json).

Đối chiếu theo24 ca, giữ3 repeat cạnh nhau:
[case-comparison.csv](../../results/official-structured-20261112/case-comparison.csv).
Bootstrap10000, seed539, lấy cụm ca trong nhóm, không lấy72 trial độc lập:

| So sánh scoreable | Paired ca/trial | Cặp env/unsupported loại khỏi scoreable | Chênh lệch pass theo ca | CI95% |
|---|---|---:|---:|---|
| A1−B1 |18/54|18/72|0|[0;0]|
| A2−B1 |14/41|31/72|0|[0;0]|
| A2−A1 |14/41|31/72|0|[0;0]|
| B1−B0, tập chung |6/18|18/36|−0,8333|[−1;−0,5]|
| A1−B0, tập chung |6/18|18/36|−0,8333|[−1;−0,5]|
| A2−B0, tập chung |5/15|21/36|−0,8|[−1;−0,4]|

CI[0;0] chỉ phản ánh observed paired-scoreable differences đều0; không chứng
minh các method tương đương trên ca bị env. Repeat thiếu khả năng chấm bị báo rõ,
không bịa pass/fail và không trở thành cụm mới; ca còn repeat scoreable được lấy
trung bình các repeat scoreable trước bootstrap. Bảng bootstrap gồm cả từng
nhóm; nhóm path không có cặp scoreable nên unavailable.
[paired-bootstrap.json](../../results/official-structured-20261112/paired-bootstrap.json).

## Audit85 environment_error và quyết định chuyển pha

Inventory85 terminal round/evaluation (mỗi trajectory chỉ một terminal env),
không đếm lặp cùng lỗi từ top-level checks và report con:

| Nguyên nhân có bằng chứng | Trial | Phạm vi | Phân loại review |
|---|---:|---|---|
| Batfish127.0.0.1:9996 connection refused |76|72 path (6×4×3), eBGP04 A2 repeat2, eBGP05 A2 repeat0/1/2|Lỗi dịch vụ evaluator thật|
| Batfish không parse static next-hop có /32 |3|static05 A2 repeat0/1/2, round2|Coverage/parser; FRR full syntax pass|
| Batfish không parse `no bgp deterministic-med` |3|eBGP01 A2 repeat0/1/2, round1|Coverage/parser; FRR full syntax pass|
| Batfish/lab disagreement |3|eBGP03 A2 repeat0/1/2, round1|Bất đồng evaluator cần giữ, không chọn bên|

Mỗi lỗi có record gốc, property và evidence trong
[environment-errors.json](../../results/official-structured-20261112/environment-errors.json).
Bản đầy đủ mọi observation/lab violation đồng thời ở local
`runs/evaluation-structured-review-20261112-01/environment-errors-full.json`.

- Với parser: syntax_checker đã pass, Batfish initIssues/parse_warnings giữ đúng
  dòng lệnh không nhận diện. Chưa có bằng chứng để gọi đó là FRR command/load
  invalid bị nhầm nhãn; không biến coverage gap thành candidate fail. Có các
  lab violation đồng thời; chúng không làm mất nguyên nhân coverage và không
  cho phép đổi trạng thái terminal.
- Với disagreement: ví dụ eBGP03 A2 repeat0 round1 có21 property bất đồng:
  lab RIB thiếu prefix (15) và reachability fail (6), Batfish dự đoán pass.
  Lab convergence cũng fail; candidate R1 có peer10.6.7.1 trong khi eth1/2
  là10.6.1.1/30,10.6.6.2/30. Đây là dữ kiện cấu hình; chưa đủ để quy toàn bộ
  bất đồng cho một nguyên nhân (policy mặc định/peering/convergence). Không
  chọn Batfish để chấm pass, cũng không dùng lab fail để tự đổi nhãn env.
- Với connection: record terminal ở từng trial chứa ConnectionError/Errno111;
  report `batfish_environment` trỏ `evaluation/batfish/report.json` (B0 nằm
  `verification/batfish/report.json`). Kiểm tra hiện tại20:25+07:
  a1-batfish exited143, OOMKilled=false, FinishedAt2026-11-12T05:42:33Z
  (=12:42:33+07); endpoint curl exit7. Exit143 không tự chứng minh ai dừng
  container hoặc nguyên nhân gốc. Log tail không có bằng chứng OOM/crash;
  chưa khẳng định root cause ngoài dịch vụ đã dừng/không kết nối được.

**BLOCKED Vietnamese.** Quy tắc lỗi đã chốt trong evaluation-readiness.md:
missing dependency/capture/API/lifecycle/tool disagreement là env; không đưa
lỗi hạ tầng vào feedback; không retry generation. Launcher gốc và launcher
root/Git đã chạy được đều assert không có environment_error trước mode sau
(`scripts/run_official_evaluation.sh` và
`runs/evaluation-official-retry-preparation-20261112-02/launch.sh`). Exit2 vì
unsupported B0 dự kiến được phép đọc kết quả, nhưng assert env vẫn chặn. Restore
pass không vượt qua assert này. Lỗi Batfish là shared service của cả hai mode,
nên không bỏ gate bằng chạy riêng Vietnamese khi dịch vụ vẫn dừng.

Xác minh tối thiểu trước quyết định tiếp theo: đối chiếu existing container
image/digest với configs/batfish.json; phục hồi đúng dịch vụ pin trong một bước
hạ tầng riêng; kiểm tra endpoint version **và** một truy vấn PyBatfish/model
read-only thực sự hoạt động. Endpoint sống không đóng hai parser gap hoặc bất
đồng BGP. Nếu cần replay candidate/control, phải chỉ định scope/dev hoặc
infrastructure sensitivity/new run/parent/reason trước, giữ primary85 env;
không tự retry official trajectory hoặc đổi evaluator trong freeze hiện tại.
Lượt kiểm tra này chưa thực hiện phục hồi/replay để giữ yêu cầu không retry.

## Vietnamese và bàn giao

`runs/evaluation-official-vietnamese-continuation-01/manifest.json` bằng toàn bộ
frozen Vietnamese manifest:24 ca×B1/A1/A2×3=216; prompt v1/2048/context8192 và
reference/fault paths đúng. Chỉ có manifest + continuation metadata,0 summary,
không results/restore. Parent `evaluation-official-vietnamese-03`, linked
completed=[]; không có lượt hoàn tất để skip hoặc tổng hợp. Chưa gọi Vietnamese,
không chạy structured/launcher cũ. Không có block lệnh chạy model vì blocker là
shared evaluator và quy tắc đã chốt, không phải chỉ thiếu mật khẩu sudo.

Ngữ cảnh launcher đã kiểm: một outer sudo, pinned
`runs/batfish-venv/bin/python` trực tiếp, GIT_CONFIG_* exact safe.directory của
`runs/dependencies/synet-v2` trong phiên; không nested sudo/global Git config.
Nếu sau này tiếp tục, phải kiểm manifest lại trước --resume, dùng đúng ngữ cảnh
này và giữ source/index freeze. Chưa stage/commit/push lúc pha còn pending.

Bảng nhỏ và script tái lập offline ở `results/official-structured-20261112/`.
Chạy `python3 results/official-structured-20261112/audit.py`; script không gọi
LLM/lab/Docker, kiểm assertions về count/hash/index/evidence/metrics và xuất bảng.
Bản observations chi tiết được xuất local dưới runs, không dùng làm file Git.
Đây là audit artifact thật, không là unit test hay một lần lab validation mới.
Danh sách đề xuất commit code/kết quả được mở rộng từng file ở hai file
`commit-code-files.txt` và `commit-results-files.txt` cùng thư mục; chưa áp dụng.

Hai danh sách có459 file code và35 file kết quả/tài liệu (gồm thay đổi có sẵn,
không chỉ file do audit tạo). Đây là inventory đề xuất, không là input để stage
hàng loạt. Bốn `docs/prompts/*.md` đang staged deletion nhằm bỏ theo dõi nhưng
file local còn tồn tại: giữ deletion, không force-add lại. Hai deletion tài liệu
`docs/handoff-session-01.md`, `docs/session-01.md` có sẵn trước audit được ghi
trong git-review.json; audit không thực hiện các deletion đó. B0/Qwen sources,
benchmark/oracle/reference, prompts/ và các lock/patch/fixtures nhỏ ở commit
code; bảng/phase reports ở commit kết quả. Không đưa runs/references/models/
hoặc bản observations đầy đủ vào hai commit. Chỉ stage sau quyết định pha và
kiểm lại source/manifest/index; thao tác stage sẽ làm Git index khác freeze.

Kiểm tra cuối lượt: artifact audit assertions đạt (gồm continuation chain),
Python compile đạt, git diff --check đạt. Không chạy lại unit suite hoặc lab vì
không đổi implementation đã freeze; các kiểm tra này không là lab validation mới.
