# Kết quả rà soát, sửa và nghiệm thu A1 — 2026-11-14

**Chưa sẵn sàng nộp.** Đây là báo cáo việc đã thực hiện, không phải đề xuất
thay thế thực thi. [Bảng nghiệm thu theo nguồn](../acceptance/README.md) là sổ
hiện tại; đánh giá67%/chọn DOCX trước đó được giữ như lịch sử và đã superseded.

## Nguồn đã chốt

Đã đọc đủ3trang `/home/xuandong/4_Ai_UngDung/Doan/docs/Group12_Proposal.pdf`,
chỉ tìm thấy một file đúng tên trong cây thư mục đồ án. SHA256:
`28cb9b5b018abad999c8775e1b3a1a357fea70cad08e9b3658bd46dcd5cf73a4`.
Đã đối chiếu đề gốc, A1/checkpoint/sản phẩm/rubric. PDF nộp yêu cầu B0 SyNET
gốc và ba nhánh Qwen; structured và Vietnamese riêng; VI–EN dev là cam kết;
model6–8B/LLM thứ hai là mở rộng. Không lấy nội dung ba nhánh trong DOCX đuôi
kép làm cam kết của PDF. Không sửa references hoặc provenance run cũ.

Chưa có văn bản góp ý riêng của Thầy có thể trích trang; baseline ngoài đã có
trong chính PDF §1/5. Chỉ dẫn người dùng về góp ý được ghi riêng, không bịa biên bản.

## Sáu đầu việc và kết quả thực hiện

| Đầu việc | Đã làm và bằng chứng | Chưa hoàn thành / điều kiện đóng |
| --- | --- | --- |
| 1. eBGP/verifier | 12controls (2dev×6variants), syntax/BF trước và sau; lab thật12/12đúng kỳ vọng,restore2/2exit0. Verifierv3 đối chiếu12/12khớp lab,0disagreement;8reference/8fault tái chấm đạt | Calibration chỉ direct IPv4 unicast/numeric ASN/traditional defaults; inherited/alternate/VRF/default khác chưa hỗ trợ. LLM BGP vẫn sai |
| 2. Survey dev | 4cặp VI–EN đã sinh8/8calls cùng model/v1/options/seed; chỉ thay intent, giữ topology/base/fixedASNs; raw/token/context/time có đủ | Graderv2 trước migration, chưa lab. Hai path qua syntax/BF không tính fullpass.6–8B không phải thiếu cam kết bắt buộc |
| 3. Sinh/sửa/demo | Audit72case-repeat mỗi mode: initial request B1/A1/A2 giống hệt; B1 đúng1call,agent≤5repair. Giữ48call/26replay diagnostic cũ; chuẩn bị/check72dev trajectories mới | Chưa có fail→feedback→modelrepair→fullpass;72trajectory mới cần chạy sudo. Không thay reference đóng vai model output |
| 4. Freeze/evaluation | 216VN/288structured nguyên trạng;1845hashVN không đổi,structured results hash khớp audit; nguồn/parent/delta phiên bản mới riêng | Chưa phục hồi đủ76structured candidate endpoints theo kế hoạch cũ;195repair chưa sinh không được nội suy. Chưa chạy eval24đã xem lại |
| 5. Metrics/thống kê | Syntax đầu/cuối,mean repairs,regression/breakage/unavailable,cost/mốc1/3/5 vàrepairsuccess. CI10.000case-cluster giữ3repeat/env, B0 đúng phần chung12/24; tách primary vàscoreable sensitivity | Recovery chưa xong nên không công bố campaign sửa đã hoàn tất; token thiếu/null vàSyNETN/A giữ đúng |
| 6. Bộ nộp/repo | README ngắn,troubleshooting một đầu mối,report8trang,slides10trang,demo replay,source sạch125tests+32case validator+CLIđạt; liên kết Markdown cục bộ đã kiểm không gãy | Chưa fresh-host Docker/model/lab acceptance, chưa video hoặcdemo tự sửa fullpass; PDF/slide là bản thảo nghiệm thu |

## Sửa đúng lớp eBGP

FRR traditional thiếu directional policy mặc định chặn trao đổi tương ứng.
Lab controls xác nhận thiếu import nhận0prefix nhưng vẫn gửi prefix; thiếu
export không gửi. Established không đồng nghĩa route exchange. Batfish Cumulus
cũ vẫn báo pass trên BGP01 khi thiếu import/export/both vàBGP02 thiếu import.

V2 thêm coverage guard, giữ lỗi môi trường thay falsepass. Sau evidence lab,
v3 biểu diễn implicit deny trong **snapshot Batfish**, ghi projection từng node.
Không đổi file candidate, cấu hình lab hoặc oracle. Không bỏ parseWarning,
initIssues, assertion, timeout, prefix/path/regression; không chọn tool thuận lợi.
Các cấu trúc ngoài calibration vẫn unsupported/environment_error.

Tái chấm **toàn bộ**16controls+26candidate đã định trước, thay riêng quan sát
Batfish và dùng lại lab đúng cấu hình/hash, không gọi model hoặc reset lab mới:
8reference pass,8fault bị bắt; candidate6pass/20fail/0env. Hai BGP cũ chuyển
env→fail,0disagreement mới. Đây là delta grader, không cải thiện generation.
Historical6pass/18fail/2env và hai raw disagreements vẫn giữ nguyên.

Driver tổng hợp mới có lỗi unpack return dict của fault_assertion ở bước cuối;
42result tool đã lưu đầy đủ. Đã sửa và finalize từ result có sẵn, không gọi lại
tool/chọn retry; dùng `faults/summary-verified.json`. Hồ sơ malformed cũ giữ tại
raw run. Không dùng lỗi driver để đổi verdict cấu hình.

## Rà và dọn repo

- Trước dọn: Git status/staged/index hash,tracked/ignored inventory,dung lượng,
  duplicate source/doc,842symlink (0dangling),README/entrypoints/manifest/evidence.
- Dọn882702bytes bytecode cache không tracked, tái sinh được; không có nhóm code
  hoặc Markdown trùng byte đủ điều kiện xóa. Không git clean/reset hoặc xóa runs.
- Giữ runs≈5.83GB vàmodels≈2.51GB vì original/continuation,rawcandidate,
  dependency/model/tokenizer vàsymlink còn dùng. Số đo là inventory trước dọn,
  không khẳng định dung lượng runtime cố định sau các run mới.
- README vàSTART-HERE cũ lưu nguyên bản trong ignored `runs/acceptance-20261114/`.
  Phase reports cũ giữ tại chỗ, thêm liên kết sổ nghiệm thu hiện tại để không
  gãy tham chiếu. References/proposal/benchmark gốc giữ nguyên.
- Không có tracked file bị ignore. Git index vàstaged diff trước/sau giống hệt;
  không commit/push. [Nhóm file đề nghị review/commit](../../results/acceptance-20261114/commit-groups.json)
  tách code/cases/prompts/pins,docs vàaggregates; nhiều thay đổi vốn có từ trước.

## Kiểm chứng đã chạy

-125unit/contract tests,32case validator vàrunnerCLI đạt trong copy629file
  source, không có `.git/runs/models/references`. Lần đầu phát hiện2test phụ
  thuộc ignored rawmanifest; đã sửa bằng contract data có kiểm drift, không skip.
-24syntax/Batfish control evaluations (12trước+12sauguard),12full lab controls,
 12Batfish semantic-parity replays và42devresult regrades; phân biệt các đơn vị,
  không cộng chúng thành số ca benchmark độc lập.
-8model generations VI–EN; không gọi thêm model khireplay/calibration.
- Bootstrap mỗi comparison chính xác10.000mẫu,
  theo ca/nhóm, toàn bộ repeat đi cùng cụm; sốcomparison xem JSON đầu ra.
- `git diff --check` đạt; PDF report8trang/slides10trang qua pdfinfo; xem trực
  quan trang6report để kiểm font/nội dung; Markdown local links không gãy.
- `run_dev_acceptance.py prepare/check` đạt, chưa sinh model ở bước này.

## Bước Terminal còn cần

Tại repo, môi trường lab hiện có và không runner khác:

```bash
runs/batfish-venv/bin/python scripts/run_dev_acceptance.py check
sudo runs/batfish-venv/bin/python scripts/run_dev_acceptance.py run \
  2>&1 | tee runs/acceptance-20261114/dev-agents-v3-terminal.log
```

Đã thử phần không cần quyền.72trajectories=8dev×3methods×3repeat, B1mộtcall,
A1/A2max5repairs, tối đa312modelcalls. Cùngv1/model/context12288/output3072;
context/output thay đổi được ghi là recipe dev mới, không single-factor causal
comparison với primary. Manifest/hash/readiness/index được khóa; resume chỉ
skip summary hoàn tất, không cứu trial dở. Runner giữ restore trongfinally.

Sau run cần đọc kết quả từng nhóm, trích quỹ đạo repair nếu thật sự có; nếu
vẫn không có thì công bố negative. Không chạy lại24eval để chọn prompt. Bảng
nghiệm thu chỉ chuyển đạt khi có evidence; không hứa điểm số hoặc100%pass.

## Hồ sơ chính

- [Calibrationv3](../../results/acceptance-20261114/ebgp-calibration-v3.json), [devregrade](../../results/acceptance-20261114/dev-regrade-v3.json).
- [VI–EN kết quả](../../results/acceptance-20261114/language-survey.json), [nội dung intent](../../results/acceptance-20261114/language-pairs.json).
- [MetricsVN](../../results/acceptance-20261114/vietnamese-metrics/summary.json), [structured](../../results/acceptance-20261114/structured-metrics-v2/summary.json).
- [PairedVN](../../results/acceptance-20261114/vietnamese-paired.json), [structured/B0](../../results/acceptance-20261114/structured-paired.json).
- [Nguồn sạch](../../results/acceptance-20261114/fresh-source-v3/summary.json), [integrity](../../results/acceptance-20261114/original-integrity.json), [cleanup](../../results/acceptance-20261114/cleanup.json).
- [Báo cáo/slide/demo](../submission/README.md), [troubleshooting](../troubleshooting/README.md), [nghiệm thu](../acceptance/README.md).

Rà cuối đã sửa lỗi helper thiếu prefix property_id khi ghép Batfish/lab. Tính lại từ54result đã lưu, không query/lab/model mới:12calibration vẫn0disagreement,26candidate vẫn6pass/20fail/0env. Artifacts có hậu tố `-canonical` là bản hiện tại; các bản trước giữ nguyên. Đã thêm test tái hiện prefix mismatch;125tests đạt trên629file source sạch. Batch dev chưa sinh model được archive bản chuẩn bị trước sửa vàprepare/check lại, không sửa run đã thực thi.
