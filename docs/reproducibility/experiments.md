## Cập nhật thực thi ngày16/11

Batch dev v1 đã hoàn tất72/72: A2 có demo tự sửa Static01 thành fullpass ở ba
repeat. Đã chấm lại85candidate endpoint lỗi structured bằng BF mới và archived
lab đúng cấu hình; primary không đổi. [Kết quả](../phases/dev-acceptance-and-recovery-20261116.md).

CLI đã có `--context-window 12288 --output-budget 3072` để tái lập settings
đã đo theo từng run, không cần đổi global hoặc sửa manifest cũ. Đối chứngv4:
`bash scripts/run_dev_v4_control.sh --check`, rồi chạy không `--check` trong
Terminal có sudo. Đây là batch dev mới, không resume v1 sau đổi source.

# Thao tác hiện tại — verifierv3

Nguồn yêu cầu: [bảng nghiệm thu](../acceptance/README.md). Hai mode, primary và
re-evaluation giữ riêng. Default-policy v3 đã calibration12controls trên lab
độc lập,8dev reference/8fault tái chấm đạt; không hỗ trợ âm thầm peer-group/VRF.

Từ source mới, sau khi thiết lập Python/Batfish/FRR/Ollama/SyNET theo pins,
chạy controls thật trước model (các thư mục output phải mới):

```bash
sudo runs/batfish-venv/bin/python scripts/benchmark_lab.py --split dev --out runs/local-dev-readiness/references
sudo runs/batfish-venv/bin/python scripts/benchmark_faults.py --split dev --lab --out runs/local-dev-readiness/faults
sudo runs/batfish-venv/bin/python scripts/run_benchmark.py --split dev --method B1 A1 A2 --input-mode vietnamese --repeat 3 --reference-evidence runs/local-dev-readiness/references --fault-evidence runs/local-dev-readiness/faults/summary.json --out runs/local-dev-agents
```

Đây là đường chuẩn settings mặc định8192/2048; recipe dev mới đã khóa tại
`scripts/run_dev_acceptance.py` dùng12288/3072 và evidence cục bộ đã kiểm hash.
Không dùng wrapper lịch sử làm bootstrap cho clone không có raw runs.
`python3 scripts/check_source_package.py --out runs/source-check-local` kiểm
nguồn sạch không cần dependencies model/lab; output mới, không ghi đè.
Không tuyên bố lệnh cần Docker/sudo đã chạy trên host sạch khi mới thử source.

Phần thiết kế/lịch sử runner bên dưới vẫn hữu ích; trạng thái nguồn hiện tại
luôn theo bảng nghiệm thu, không theo những ghi chú UNVERIFIED ban đầu.

# Runner, benchmark và phân tích

`data/benchmark/manifest.json` mô tả 8 dev/24 evaluation, mỗi nhóm 2/6.
Mỗi ca có public.json, base/, oracle.json và reference/ riêng. Generator là bảng
scenario do người thiết kế viết, không lấy output LLM hoặc SyNET làm đáp án.
Các reference mới có comment UNVERIFIED; evidence kiểm được phần nào báo phần đó.
Ba ca `data/dev` và log one-pass cũ vẫn giữ để tái lập, không tự coi chúng là
baseline structured mới. Bản đã nộp Group12_Proposal.pdf đã đối chiếu đủ3trang; xem docs/acceptance/README.md.

## Hai input mode và prompt

`benchmark.load_public` chỉ đọc manifest/public/topology/base. Model loader không
được đọc oracle/reference. Structured bỏ intent Việt, gửi specification công khai.
Vietnamese bỏ structured traffic/protocol requirements, gửi mô tả Việt tương
đương, topology/base và fixed ASNs khi có eBGP. Không trộn hai bảng kết quả.
Public OSPF cost/area là ràng buộc cố định của đề bài, không phải cost được suy
ngược từ solution. Public đường đi là yêu cầu của người vận hành, không phải
đường do adapter tìm hộ. Các ca Việt được render đầy đủ từ public specification,
không đọc oracle để thêm thông tin.

Prompt đầu `prompts/frr-system-v1.txt` giữ nguyên nội dung pilot one-pass ban đầu;
version/hash ở prompts/manifest.json. Các method dùng cùng prompt/settings đầu
trong cùng mode. Một quỹ đạo độc lập cho mỗi method/case/repeat. Lịch sử giữ raw
assistant candidate + feedback của đúng quỹ đạo; trạng thái lab luôn reset sạch.
A1 feedback đúng một trong hai literal PASS/FAIL; không kèm số lỗi, device,
exception hoặc logs. Environment_error không được đưa vào vòng sửa. A2 chỉ nhận
các violation đã quan sát với device/property/expected/observed/evidence/tool,
không nhận toàn bộ oracle/check inventory hay reference config.

B1 đúng một chat request. Output parse/cut/syntax lỗi giữ nguyên raw và fail;
không retry format. A1/A2 tối đa 6 generation, dừng pass hoặc lỗi hạ tầng;
ngân sách hết còn vi phạm là fail. Không thực thi shell do model sinh. Chỉ config
qua policy/FRR syntax gate và deployment riêng của evaluator được apply.

## Artifacts và retry

Manifest khóa model digest, settings/seed/context/output, dataset/code/prompt/
Dockerfile/patch hash, split, mode, tool versions, timeout, repair budget/coverage.
Mỗi round giữ request/raw response, candidate router, evaluation, repair index,
metrics API, thời gian HTTP và tích lũy token/LLM/verifier/total. Metric thiếu là
null + lý do. API total và HTTP wall khác nhau, không cộng trùng submetrics.
B0 giữ adapter/solver/verifier/total riêng; token not_applicable.

Output mới tạo với exist_ok=False. Resume chỉ skip summary hoàn tất khi manifest
khớp; round/trial dở giữ nguyên và không tự sinh lại. Không retry generation.
Nếu cần retry hạ tầng, dùng run directory mới, ghi parent run/trial và nguyên nhân
trong manifest bổ sung; báo cả bản lỗi và bản retry, không chọn best-of. Runner
không tự quyết định hạ tầng retry. Trial có unsupported vẫn giữ trong coverage.

## Lệnh chuẩn bị đánh giá chính thức

Chưa chạy LLM trên evaluation. Chỉ chạy sau khi design/prompt/readiness được kiểm
lại; hiện thiếu lab evidence mới cho toàn bộ benchmark và seeded faults mới.
Các lệnh sau đã có CLI; manifest-only không gọi model hoặc sửa lab:

```sh
python3 scripts/run_benchmark.py --split evaluation --method B0 B1 A1 A2 \
  --input-mode structured --repeat 3 --manifest-only \
  --out runs/manifests/evaluation-structured-new
python3 scripts/run_benchmark.py --split evaluation --method B1 A1 A2 \
  --input-mode vietnamese --repeat 3 --manifest-only \
  --out runs/manifests/evaluation-vietnamese-new
```

Kiểm reference/fault là kiểm chất lượng bộ chấm, không dùng LLM evaluation:

```sh
sudo timeout 14400s runs/batfish-venv/bin/python scripts/benchmark_lab.py \
  --split evaluation --out runs/benchmark/evaluation-lab-new
sudo timeout 14400s runs/batfish-venv/bin/python scripts/benchmark_faults.py \
  --split evaluation --lab --out runs/benchmark/evaluation-faults-lab-new
sudo runs/batfish-venv/bin/python scripts/run_benchmark.py \
  --split evaluation --method B0 B1 A1 A2 --input-mode structured --repeat 3 \
  --reference-evidence runs/benchmark/evaluation-lab-new \
  --fault-evidence runs/benchmark/evaluation-faults-lab-new/summary.json --out runs/experiments/evaluation-structured-new
sudo runs/batfish-venv/bin/python scripts/run_benchmark.py \
  --split evaluation --method B1 A1 A2 --input-mode vietnamese --repeat 3 \
  --reference-evidence runs/benchmark/evaluation-lab-new \
  --fault-evidence runs/benchmark/evaluation-faults-lab-new/summary.json --out runs/experiments/evaluation-vietnamese-new
```

Bằng chứng fault lab evaluation hiện chưa sẵn sàng; lệnh trên tạo nó bằng tool thật, không tạo file giả VERIFIED.
Runner từ chối sinh khi reference/fault evidence không đủ. Chọn --split dev để
pilot benchmark đầy đủ khi reference/fault dev đã đủ; legacy pilot ba ca có
runner scripts/experiment.py riêng. Không gọi manifest-only là experiment pass.

## Thống kê

Chuẩn hóa results thành rows: case_id/task_group/repeat/method/status/input_mode.
`python3 scripts/analyze.py ROWS.json --left A2 --right B1` (tương tự A1-B1,
A2-A1, A1-B0/A2-B0/B1-B0 trên coverage chung). Bootstrap 10.000 lần theo ca trong
mỗi nhóm, giữ mọi repeat/phương pháp cùng ca. Không coi vòng sửa hay 72 lượt là
72 bài toán độc lập. Công bố số paired_cases/paired_trials, lỗi môi trường và
unsupported; không suy tương đương chỉ vì CI chứa 0. Code chưa tạo số liệu thống
kê cuối kỳ khi chưa có experiment chính thức. B0 repeats chỉ đo cùng bài toán.

## Đối chiếu proposal và phiên bản v2

Đã chọn đúng proposal có SyNET trong docs cấp trên; xem results/proposal-source.json.
Pilot legacy `dev-structured-pilot-01` giữ nguyên version đang chạy. Audit local
đã thấy input token bị cắt ở một số vòng và context shift trong serve.log; không
coi các vòng đó là bằng chứng đủ điều kiện khóa thí nghiệm chính thức.

Benchmark v2 tách `reference-design.json` (cost để dựng cấu hình tham chiếu) khỏi
public input. Public chỉ có path/protocol/prefix policy và ràng buộc operator;
không có next-hop route đáp án, bảng interface cost được suy để làm path đạt,
hay inventory phép kiểm prefix. Cost 10 trong legacy dev OSPF 01 là ràng buộc
operator gốc, được giữ riêng dạng uniform_link_cost; không bỏ oracle đó để pass.
Oracle mới kiểm cả giao thức học LAN xa, không chỉ reachability.

Tokenizer của đúng Qwen được khóa revision/hash; chỉ tải tokenizer JSON, không
thêm model/weights. Venv riêng runs/tokenizer-venv dùng tokenizers/Jinja; template
Ollama pin hash. Local count đã khớp API ở 8 first requests kiểm thực tế.
Chuẩn bị bằng `python3 scripts/prepare_tokenizer.py`. Không dùng một generation
phụ để đếm token, nên không phá one-pass baseline.

Policy v2 ở prompts/repair-policy-v2.json: initial public input luôn giữ nguyên,
lịch sử chỉ giữ candidate/phản hồi gần nhất cho cả hai agent; A1 chỉ FAIL, A2
nhận stable prefix các vi phạm có observation giới hạn/evidence path. Đếm toàn
bộ prompt đã template, reserve num_predict và 64 token trước mỗi call; không đủ
thì dừng context environment_error trước generation. Không cắt input âm thầm.
Settings v2 khảo sát context 8192, vẫn đúng Qwen/digest/output limit; cần pilot
thực để chốt tài nguyên. Không dùng kết quả evaluation để chọn policy này.


## Validation workflow v2 có liên kết

```sh
sudo runs/batfish-venv/bin/python scripts/dev_acceptance.py \
  --out runs/dev-acceptance-new --vietnamese-pilot
```

Workflow manifest khóa code/dataset/settings trước bước reference. Khi sửa lỗi
grader sau một validation bị chặn, dùng output mới và --parent-run OLD; không
resume bằng source khác và không ghi đè kết quả. v2-01 đã bị chặn trước generation:
FRR BGP summary top-level bị parser cũ hiểu sai; OSPF chốt trước khi R3 học đủ
prefix. Đã sửa bằng JSON thật và chờ toàn bộ prefix dương bắt buộc, không đổi
oracle/reference. Trạng thái false convergence/bất đồng cũ vẫn được giữ.

Lệnh dev_acceptance restore lab cả khi lỗi hoặc verify-only; workflow completed
không có nghĩa mọi method pass. 32 trial structured / 24 trial Vietnamese dev
(repeat 1) được lưu riêng. Token/thời gian là cumulative trong trajectory, cộng
trial_total_seconds cho setup; B0 có solver/adapter/verifier/total riêng. Pilot
legacy B0 thiếu verifier wall/outer total được ghi null trong summary tổng hợp,
không suy bằng 0 hoặc bịa lại timestamp.


## Đo kết nối có hướng

v2-02 giữ bất đồng: thiếu đường về làm ping fail dù chiều đi được Batfish chấp
nhận. Không chọn kết quả thuận lợi và không hạ oracle. Bộ đo mới dùng worker
root bắt ICMP echo request trong network namespace của đúng container có nhãn
lab dự án. Capture sẵn sàng trước hai probe TTL 64; chỉ lưu header nguồn/đích,
ID/sequence/TTL/interface, không payload. Gói tại đích chứng minh chiều đi;
TTL giảm liên tiếp và adjacency chứng minh đường quan sát. Thiếu capture/hop
là thiếu bằng chứng, không suy đường tắt; worker lỗi là environment_error.
Ping/traceroute vẫn giữ nguyên log diagnostic, không ép kết quả chiều đi theo
khả năng echo reply quay về. Hữu hạn probe không chứng minh ECMP/all_paths.

Lượt kiểm chứng code mới (chỉ dev, parent giữ nguyên):

```sh
sudo runs/batfish-venv/bin/python scripts/dev_acceptance.py \
  --out runs/dev-acceptance-v2-03 \
  --parent-run runs/dev-acceptance-v2-02 --vietnamese-pilot
```

v2-03 phải kiểm chứng runtime phép đo này trước khi công bố kết quả pilot mới.


## Freeze READY sau peering parity — 2026-11-12

Xem [readiness hiện tại](../phases/evaluation-readiness.md) và
[parity từng ca](../phases/ebgp-peering-parity.md). Các blocker/preparation cũ ở
trên là lịch sử. Freeze mới runs/evaluation-peering-parity-20261112-01 khóa v1,
budget2048 và public eBGP đồng bộ; reuse controls thật có proof semantics/hashes.
Lệnh chuẩn bị `bash scripts/run_official_evaluation.sh` kiểm gate/fingerprint rồi
mới chạy tuần tự hai mode. Chưa thực thi benchmark chính thức; không dùng các
manifest-only như kết quả hoặc resume output pilot cũ.
