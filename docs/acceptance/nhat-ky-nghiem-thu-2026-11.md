# Nghiệm thu A1 — nguồn đã nộp, cập nhật 2026-11-17

## Bổ sung 2026-11-24 — ba cột nghiệm thu độc lập

| Hạng mục | Đã triển khai chức năng | Kiểm chứng tính đúng công cụ | Hiệu quả model đo được |
|---|---|---|---|
| Prefix-level repair + native origin witness | Có, opt-in v4, không tự sửa quyết định | Unit/contract đạt; syntax/scope pass; grader5module không đổi | Hai call7B no-op, Batfish vẫn E; không có full pass mới |
| Controller chung8dev | Có, manifest72trajectory, context preflight8input | 9contract/mock tests và16/16control lab đạt; đã freeze | 0trajectory mới, chưa kết luận cải thiện |

[Báo cáo và lệnh](../phases/bgp-plan-study-20261120.md#tiếp-tục-ba-mục--2026-11-24)
· [Receipt](../../results/dev-hybrid-preparation-20261124/summary.json).
Đây là mở rộng phương pháp dev, không bổ sung điều kiện bắt buộc mọi BGP/model
phải pass. Primary/B0/proposal đã nộp giữ nguyên. Bộ nộp chưa đủ nghiệm thu.

**Chưa sẵn sàng nộp.** Bảng này thay việc dùng phần trăm tự chấm để nghiệm thu.
Nguồn quyết định cam kết là bản PDF người dùng xác nhận đã nộp, đã đọc đủ 3 trang:
`/home/xuandong/4_Ai_UngDung/Doan/docs/Group12_Proposal.pdf`.
SHA256 `28cb9b5b018abad999c8775e1b3a1a357fea70cad08e9b3658bd46dcd5cf73a4`.
Chỉ tìm thấy một PDF đúng tên trong thư mục đồ án. Đề gốc:
`/home/xuandong/4_Ai_UngDung/Doan/docs/NT539.R11_DeTai_CuoiKy.pdf`,
SHA256 `518fac5a9aac95f0be10535635061086dbf41fa94e204074f326160fdf8b87bf`.

PDF nộp có **B0 SyNET, B1 one-pass, A1 PASS/FAIL, A2 structured errors**;
structured synthesis và Vietnamese end-to-end tách riêng; **Việt–Anh dev bắt buộc,
6–8B là mở rộng** (§3, tr.1; §7, tr.3). PDF dài 3 trang trong khi đề gợi ý proposal
1–2 trang; đây là hồ sơ đã nộp, không sửa lịch sử để che chênh lệch hình thức.

Hai DOCX không thay PDF: bản đuôi đơn `Group12_Proposal_SyNET_Baseline.docx`
có bốn nhánh; bản có dấu cách đầu ` Group12_Proposal_SyNET_Baseline.docx.docx`
có ba nhánh và cam kết khảo sát 6–8B khác PDF. Hash cả bốn nguồn và staging ban
đầu ở [sổ nguồn](../../results/acceptance-20261114/source-and-git-baseline.json).
Không đổi `results/proposal-source.json` hoặc provenance các campaign cũ.

Chưa tìm thấy văn bản góp ý sau nộp độc lập có thể trích trang về baseline ngoài.
Yêu cầu này có trong chỉ dẫn người dùng/AGENTS và đã có ngay trong PDF nộp §1/5;
không gán lời nguyên văn cho Thầy khi không có biên bản/email gốc.

## Bảng nghiệm thu

Đạt = có bằng chứng đúng phạm vi; một phần = có triển khai nhưng còn điều kiện;
chờ lab = đã chuẩn bị/chạy offline, chưa nghiệm thu lab; mở rộng = không bắt buộc.
Lượt tool pass, fixture và full intent pass là ba đơn vị khác nhau.

| Nguồn, trang/mục | Yêu cầu | Bằng chứng hiện tại | Trạng thái | Còn thiếu | Điều kiện đạt |
| --- | --- | --- | --- | --- | --- |
| Đề tr.2 A1 | Intent tự nhiên → sinh → kiểm → sửa | [Dev72 và proof](../../results/dev-acceptance-20261116/repair-demo.json), raw model/candidate/feedback | Đạt chức năng trên Static01 vàBGP01 dev | BGP02 prefixpolicy cònfail | Static01 A2 fail→feedback→repair→ba tool full pass, cả3repeat; không suy mọi intent đều đạt |
| Đề tr.2 A1; PDF §5 tr.2 | B1 một lần, không feedback/retry | Primary hai mode vàdev72: request đầu giống nhau,B1 một call | Đạt đã kiểm | Kiểm lại manifest khi đổi phiên bản | Cùng input/model/initial prompt/settings, chỉ khác feedback |
| Đề tr.1 checkpoint | Prototype, testset, kết quả baseline | 32 ca, controls lab, B0/B1 primary | Đạt về artifact hiện có | Không suy đã trình bày đúng checkpoint | Nhóm cung cấp hồ sơ trình bày nếu cần xác nhận hành chính |
| Đề tr.2 rubric | Bài toán15/hệ thống25/eval30/giới hạn15/trình bày15 | [Bộ báo cáo](../submission/README.md) | Một phần | Phản biện/demo thật | Có dẫn chứng cho cả năm phần; không suy điểm từ progress |
| Đề tr.2; PDF §7 tr.3 | Code, README tái lập | Source copy sạch157tests+32case validator+CLI | Đạt offline, một phần vận hành | Fresh-host lab acceptance | Dựng lại dependencies/model/lab từ pins vàchạy controls thật |
| Đề tr.2; PDF §7 tr.3 | Báo cáo6–10trang,slides,video/demo | [Bộ nộp](../submission/README.md),8trang/10slide vàdemo repair cóproof | Bản thảo cập nhật | Video hoặc demo trực tiếp vàreview trình bày | Không giả replay evidence thànhgenerationlive mới |
| PDF §2 tr.1 | IPv4 static/OSPF/eBGP/prefix/path/regression | `data/benchmark`, hai topology, reference/fault 8/8 | Một phần | eBGP generation còn fail; coverage ngoài direct IPv4 | Dương tính và từng lỗi gieo được chấm đúng; không bỏ check |
| PDF §3 tr.1 | 32ca:8dev+24eval,4nhóm cân bằng | `data/benchmark/manifest.json`, validator | Đạt dữ liệu | Giữ split bất biến | 2dev+6eval/nhóm, public/oracle/reference tách biệt |
| PDF §3 tr.1 | Vài cặp intent Việt–Anh trên dev | `scripts/survey_languages.py`, 4 cặp khóa trước sinh | Đạt khảo sát:8/8replay,VI vàEN mỗi1P/3F/0E | Chưa đủ mẫu để kết luận tương đương ngôn ngữ | Cùng nghĩa/input khác chỉ ngôn ngữ, cùng model/options; không gọi structured là English |
| PDF §3/7 tr.1/3 | Model6–8B, LLM thứ hai | Chưa có khảo sát thật | Mở rộng | Chưa thực hiện | Nếu làm: ghi digest/context/tài nguyên/token/time; không thay SyNET |
| PDF §3/5 tr.1/2 | Hai lab tuần tự,3repeat,lab sạch | Dev72/72, lifecycle vàrestore pass | Đạt batch đã chạy | Fresh readiness cho batch mới | Không suy service luônUp từ restore cũ |
| PDF §4 tr.1 | Ba tool thật, syntax gate trước lab | FRR parser+daemon, BF queries, lab path capture | Một phần | Default direct IPv4 đã calibration; inheritance/alternate policy còn giới hạn | Đủ check có evidence; lỗi hạ tầng/unsupported không pass |
| PDF §4/5 tr.1/2 | 0initial+max5repair,hai quỹ đạo,mốc1/3/5 | Dev72/raw/metrics,3repair thànhcông trên1ca | Đạt cơ chế vàdemo quan sát | Hiệu quả rộng còn hạn chế | Báo cảkết quảâm vàCI theo ca |
| PDF §5 tr.1–2 | SyNET gốc,pin/adapter khôngsolver thaythế | Pin gốc và[recovery/common sensitivity](../../results/structured-saved-recovery-20261116/b0-b1-common-sensitivity.json) | Đạt baseline trongcoverage khóa | Không phủOSPF/eBGP adapter | Không thayB0 bằngreference, giữ unsupported |
| PDF §5/6 tr.2 | Coverage SyNET,unsupported/timeout/unsat riêng | Primary72 giữ18P/36U/18E; sensitivitycommon B0=36/36pass | Đạt trên12/24ca đã khóa | Không suycoverage24/24 hoặcbaselineNL | Báomẫusố24vàphầnchung12, không gộpU thànhfailLLM |
| PDF §5 tr.2 | Structured chung4nhánh;VN riêng3Qwen | Structured288 vàVN216 gốc | Đạt tách mode | Re-evaluation chỉ sau calibration | Không trộn input mode, không lấy kết quả tốt nhất |
| PDF §4/5 tr.1/2 | Không oracle/ref rò vào model,B1 không được cứu | `model_request`, tests payload, raw requests | Đạt kiểm tra hiện có | Kiểm lại manifest mới | Generator chỉ public/topology/base; evaluator mới đọc oracle |
| PDF §4 tr.1 | Fail/environment/unsupported/bất đồng giữ nguyên | Primaryimmutable;85endpoints re-eval27P/51F/7E riêng | Đạt bảo toàn | Parsercoverage còn7error | Không bỏ warning/check hoặcchọn bên thuậnlợi |
| Đề A1; PDF bảng §5 tr.2 | Syntax đầu/cuối,intent,mean repairs,token,time LLM/tool/total | [VN primary](../../results/official-vietnamese-20261114/summary.json), [metrics](../../results/acceptance-20261114/vietnamese-metrics/summary.json) | Có số liệu | Đã thêm dev/recovery riêng; không giả chi phí repair chưa sinh | Nêu mẫu số/null, cả unsuccessful; SyNET token N/A |
| PDF §5/6 tr.2 | Hồi quy,breakage,repair success,mốc1/3/5 | `report_acceptance_metrics.py`, JSON cả hai mode | Có số liệu primary | Một số vòng không tới kiểm tra; không được suy pass | Báo preserved/breakage/unavailable; chi phí chỉ vòng đã sinh |
| PDF §6 tr.2 | Paired delta,CI95%,10.000case-bootstrap theo nhóm | `analysis.py`, primary paired-bootstrap/VN summary | Đạt primary, một phần bộ nộp | DevCI vàB0/B1sensitivity đã bổsung; agentcontinuation chưa đầyđủ | Giữ toàn bộ repeat/phương pháp trong cụm; env và coverage công khai |
| PDF §7 tr.3 | Freeze dev trước eval,giữ log cả fail | Manifest/hash/raw runs, hồ sơ lịch sử không sửa | Một phần | Phiên bản mới chưa freeze đầy đủ | Đủ dev calibration; eval24 đã xem phải ghi re-evaluation |
| Góp ý sau nộp theo người dùng | Baseline ngoài không LLM | PDF §1/5 đã có SyNET; chưa có văn bản góp ý riêng | Nguồn PDF xác nhận yêu cầu | Biên bản góp ý độc lập nếu cần | Không suy nội dung khác ngoài bằng chứng |
| Phần mở rộng | UI,fine-tuning,model thứ hai full eval | Không triển khai | Ngoài bắt buộc | Không chặn nghiệm thu | Chỉ làm sau cam kết bắt buộc |

## Sáu đầu việc thực thi

| Đầu việc trong báo cáo cũ | Kết quả lần rà soát này | Phần còn thiếu / điểm chặn |
| --- | --- | --- |
| 1. Calibration eBGP/verifier | 12controlslabv3;readiness8reference/8fault đạt;4controls remediation đạt;3staticmodelcandidate fullpass | BGP01candidate khác còn2bất đồng vàlỗi prefix đồng thuận;19entrylab hoàn tất;v5coverageguard và14savedregrade giữ8controlstable |
| 2. Survey dev | VI–EN4cặp/8calls+lab: mỗi ngôn ngữ1P/3F/0E;7B đã tải/pin digest+tokenizer | Survey7B2BGPca hoàn tất với2initialsyntaxfail;6–8B là mở rộng, chưa thaymodelmặc định;4cặp không chứng minh tương đương |
| 3. Dev trajectories/demo repair | V1 cóA2staticrepair3repeat;BGP01v9repairfullpass;task-aware72=45P/23F/4E;staticendpointview3/3fullpass | Task-awareB1/A1/A2 cùng15/24pass, chưa lợi ích tự sửa;BGP02policy chưa modelpass;recipe mới cần đối chứng8dev |
| 4. Freeze/evaluation | Giữ216VN/288structured gốc;85endpoint re-evaluation riêng | 228repairchưa sinh không nội suy;chưa freeze phiên bản mới hoặc re-evaluate24ca đã xem |
| 5. Metric | Primary/dev metrics+CI case-cluster;task-aware145calls/494603input/170109output;B0/B1common12ca | Chi phísurvey7B đã ghi riêng;calibrationlab19 vàv5regrade14 đã có;không gộpdiagnostics vào primary hoặc endpoint thànhfulltrajectory |
| 6. Bộ nộp/repo | Report8trang/slides10trang đã xuất lại18/11;README/demo/acceptance cập nhật;177core+18ops tests đạt | Fresh-hostlab,reviewbộ nộp vàvideo/demo trực tiếp chưa nghiệm thu;chưa sẵn sàng nộp |

[Troubleshooting](../troubleshooting/README.md) là đầu mối lỗi duy nhất.
[Báo cáo cũ](../phases/project-status-and-completion-plan-20261114.md) giữ làm lịch sử;
phần chọn DOCX và yêu cầu6–8B của nó đã bị PDF nộp thay thế, không là sổ nghiệm thu hiện tại.

## Bằng chứng cập nhật sau calibration lab

- [V3 calibration](../../results/acceptance-20261114/ebgp-calibration-v3.json):12/12controls khớp lab,restore2/2exit0. Scope direct IPv4/FRR traditional; không suy hỗ trợ mọi policy.
- [Dev regrade](../../results/acceptance-20261114/dev-regrade-v3.json):8reference/8fault đạt,26candidate6pass/20fail/0env; zero model calls. Hai verdict lịch sử env giữ nguyên trong run cũ.
- [Khảo sát Việt–Anh](../../results/acceptance-20261114/language-survey.json), [nội dung cặp intent](../../results/acceptance-20261114/language-pairs.json):8calls,graderv2 trước semantic migration; path thiếu lab không full pass.
- [Công bằng phương pháp](../../results/acceptance-20261114/method-parity.json):72case-repeat mỗi mode có request đầu giống hệt giữaB1/A1/A2; B1 đúng1call,agent≤5repair.
- [Nguồn sạch](../../results/acceptance-20261114/fresh-source-v3/summary.json):125unit/contract tests,32case validator vàCLI đạt; không có runs/models/references/.git. Đây chưa là fresh-host lab.
- [CI VN](../../results/acceptance-20261114/vietnamese-paired.json), [CI structured/common SyNET](../../results/acceptance-20261114/structured-paired.json):10.000case-bootstrap,giữ3repeat/env; old scoreable sensitivity giữ riêng.
- [Integrity](../../results/acceptance-20261114/original-integrity.json):1845VN hashes không đổi,structured288/results hash khớp audit gốc,index staged không đổi.

Batch dev v1 và v4 đều hoàn tất 72/72. V4: 30P/33F/9E, chín lỗi HTTP timeout; không thay mặc định v1 vì regression static/path. [Đối chiếu](../../results/dev-v4-20261117/prompt-comparison.json).

## Bằng chứng ngày16/11

- [Dev72/72](../../results/dev-acceptance-20261116/summary.json), [demo tự sửa](../../results/dev-acceptance-20261116/repair-demo.json), [CI theo8ca](../../results/dev-acceptance-20261116/paired.json).
- [Toàn bộ85endpoint re-evaluation](../../results/structured-saved-recovery-20261116/all-85-summary.json):27pass/51fail/7error;khôngmodel/labmới.
- [Sáu đầu việc cập nhật](../phases/dev-acceptance-and-recovery-20261116.md), [source sạch137tests](../../results/dev-acceptance-20261116/source-check-final/summary.json).

## Thực thi tiếp ngày17/11

[Vòng sửa BGP và replay Việt–Anh](../phases/dev-next-20261117.md): giữ kết quả âm,
replay đủ8candidate ngôn ngữ đãkhóa đã hoàn tất;2P/6F/0E,restorepass. [Kết quả](../../results/language-lab-20261117/summary.json).

Khảo sát ngôn ngữ được nghiệm thu về thực hiện và số đo; không yêu cầu mọi candidate phải pass. Các verdict graderv2 cũ giữ nguyên; replay ngày17/11 là re-evaluation cùng candidate, không mẫu mới.

BGPv6 mới: [1P/1F/0E full lab](../../results/bgp-peer-v6-20261117/lab-summary.json); không sửa số liệu cũ hoặc coi initialpass làrepair thànhcông.

BGP02 sửa bằngfeedbackv1/v2 vẫn lặp nguyêncandidate,0/2repairdiagnosticpass.
[Đối chiếu](../../results/bgp-peer-v6-20261117/repair-feedback-comparison.json).
Hiệu quảtựsửaBGP chưađạt; demoStatic01 không thay thế kết quảâm này.

Gate hiện tại:syntax loaded-policy-refs-v2/BF policy-reference-guard-v4;
12FRR controls và6BF checks calibration đạt. V8 BGP01 vẫn giữ environment_error
17bất đồng,không đổi verdict lịch sử. [Chi tiết](../phases/policy-reference-guard-20261117.md).

Dev context-feedback mới: model sửa syntax cả2ca;BGP01đạt offline,chờlab;
BGP02 còn5prefixleak. [Evidence](../phases/bgp-context-repair-results-20261117.md).
Không tính làfullpass/tựsửaend-to-end trước mandatorylab.

Contextfeedback đã cófull lab: [BGP01fail→modelrepair→pass](../../results/bgp-context-repair-20261117/repair-demo.json).
BGP02 vẫnfail,0bấtđồng,restorepass;[bước vòng2](../phases/bgp-context-repair-fullpass-20261117.md).
Không suy toàn bộBGP policy đãđạt hoặc cậpnhậtprimary từmột ca dev.

BGP02 đãđo đủ5repair,endpointfail vớiBFvòng5 vàlab đúngconfighash từvòng1;
không đổi primary hoặc tính thànhfullsuccess. [Budget/metrics/readiness](../phases/bgp-budget-completed-and-dev-readiness-20261117.md).

Readiness03 hoàn tất: 8/8 reference full pass (reuse đúng hash workflow02), 8/8 lỗi gieo bị phát hiện ở Batfish/lab; restore pass. [Audit và đối chứng dev72 đã chuẩn bị](../phases/task-aware-dev-20261118.md). Chưa có kết quả model từ batch mới; nghiệm thu so sánh cuối và môi trường máy sạch vẫn thiếu.

Cập nhật18/11: đối chứng dev72 đã hoàn tất45P/23F/4E; cả B1/A1/A2 đạt15/24, không có ca tự sửa fullpass trong batch này. Nghiệm thu hiệu quả tự sửa chưa đạt bằng chứng cải thiện. [Báo cáo và phần còn thiếu](../phases/task-aware-dev-results-20261118.md).

Khắc phục18/11: endpointview công khai cho3staticcandidate qua syntax/scope/BF, lab còn thiếu.10diagnosticcalls gồm cả kết quả âm tính được giữ riêng; không đổi điểmprimary hoặc coi là A2benchmark.168tests vàsource-onlychecks đạt. [Lệnh nghiệm thu lab đã khóa8entry](../phases/candidate-facts-remediation-20261118.md).

Nghiệm thu remediation18/11:3staticcandidate/2ca fullpass qua đủtool,4controls đạt kỳ vọng, gồm model sửa từ lỗi thật. Publictopologyview thay đổi nên đây là diagnostic, không phải bằng chứng A2benchmark mới. BGP01còn2bất đồng và lỗi prefix đồng thuận;BGP02chưa giải quyết. [Audit và giới hạn](../phases/routing-remediation-completed-20261118.md).

[Đợt hoàn thiện18/11 và19entrylab đã khóa](../phases/bgp-completion-work-20261118.md):12candidatecalls+1warmup;chưa cóBGPfullpass mới. Compilerkhông đổi defaultmethod hoặcscoreprimary;phần mở cần bằng chứng lab.

[BGPcalibration19entry hoàn tất18/11](../phases/bgp-semantic-calibration-completed-20261118.md):nonconnectedorigination ngoài coveragev5;modelBGPchưa passmới. Đây là giới hạn verifier được ghi rõ, không phải sửa model thành công.

## Rà riêng ba mức bằng chứng — 2026-11-20

[Bảng đợt BGP mới](../phases/bgp-plan-study-20261120.md#nghiệm-thu-và-điểm-dừng) tách chức năng triển khai, tính đúng công cụ và hiệu quả model. Hybrid renderer/sender-export đã triển khai và có offline evidence; lab calibration đã đạt10/10control và restorepass, pilot B1 đầu có IR/syntaxpass, labfail/BFcoverageerror và restorepass;5trajectory chưa sinh. Không thêm điều kiện mọi BGP02/model phải pass; không đổi verdict primary/B0. Fresh-host, demo/video và review bộ nộp vẫn cần bằng chứng riêng.

Cập nhật kết thúc21/11: Đóng pilot hybrid: chức năng đã triển khai;10control tool đúng kỳ vọng; hiệu quả model: IR/syntax6/6, full0/6,6coverageerror,0repair. Chưa đủ bằng chứng chọn/freeze hybrid thay phương pháp cũ. [Kết luận và handoff](../phases/bgp-plan-study-20261120.md).

## Nghiên cứu mở rộng public precheck — 21/11

| Chức năng đã triển khai | Tính đúng công cụ đã kiểm chứng | Hiệu quả model đo được |
|---|---|---|
| Precheck public/feedback opt-in, khôngsửaIR hoặc defaultpipeline |2positive/5negative trongscope đúng kỳvọng;3negative export nằmngoàiscope, vẫnmandatorygrader; nonconnected chỉcoveragewarning |MộtA2diagnostic sửa14exportattachments; labH1↔H3/convergencefail→pass, nhưngleakH2; BFcoverageerror, chưafullpass/repairgain toànintent |

[Report/delta/launcher](../phases/bgp-plan-study-20261120.md#nghiên-cứu-khắc-phục-sau-pilot--public-necessary-precheck-2026-11-21). Không thay nghiệmthu hoặc sốliệu pilot đãđóng.

Cập nhật hiệu quảmodel21/11: mộtA2diagnostic đã có labproof H1↔H3/convergencefail→pass, nhưng pháno-exportH2; finalE vìcoverage/bất đồng, chưafullpass. Đây làsửa mộtphần kèmregression, khôngthay scorehoặcnghiệmthupilot cũ. [Evidence](../../results/bgp-public-precheck-20261121/lab-comparison.json).

## Cập nhật 22/11 — bằng chứng full pass một ca BGP02

| Chức năng đã triển khai | Tính đúng công cụ đã kiểm chứng | Hiệu quả model đo được |
|---|---|---|
| Structured origin updates theo ID; policy/state được giữ theo contract, model chọn giá trị mới | 245 tests; grader chính không đổi hash; final syntax/scope/BF/lab/export PASS, 0 disagreement, restore pass; literal update và189artifact được đối chiếu | Một ca dev BGP02 full pass sau chuỗi diagnostic có giám sát/đổi contract; giữ cả proposal scope failure. Chưa là benchmark A2 freeze hoặc kết luận hơn B1/A1 |

[Proof](../../results/bgp-policy-and-coverage-20261121/full-pass-proof.json), [phạm vi và inventory8dev](../phases/bgp-plan-study-20261120.md#đóng-chuỗi-sửa-kết-quả-cuối-và-phạm-vi-kết-luận). Chưa hoàn tất controller/common-contract comparison, fresh-host/live demo/video/review bộ nộp. Không đổi score primary hoặc các yêu cầu từ PDF đã nộp.

Bằngchứng cuối đãkiểm:245tests,205artifact/237evidence references và181checks. Bundle chỉevidence đãtest relocation; fresh-host/live-intent/video vàgenericmethod8devvẫncầnlàm. [Receipt](../../results/bgp-policy-and-coverage-20261121/bundle-receipt.json).


### Cập nhật22/11 — public action guard (không đổi primary)

| Hạng mục | Chức năng | Tính đúng công cụ | Hiệu quả model |
|---|---|---|---|
| Atomic public guard | Đã triển khai, bác toàn transaction sai | 130 BGP tests; audit10fixtures, không thay grader | 4deviceASN+2remoteASN trong đề xuất được sửa;9→3publicerrors |
| BGP01 action repair | Có continuation với cap/stagnation | Dừng thật sau candidate lặp, không áp lab | Export chưa sửa;0accepted transaction/0fullpass mới |

[Evidence](../../results/bgp-action-guard-20261122/summary.json). Không tự thêm
điều kiện mọi ca/model phải pass vào cam kết. Proof BGP02 và số liệu gốc giữ riêng.


### Cập nhật22/11 — inline-policy diagnostic

| Phần | Chức năng đã triển khai | Tính đúng công cụ | Hiệu quả model đo được |
|---|---|---|---|
| Inline permit/deny, field edit | Có, opt-in, không thay raw pipeline | 148BGPtests; controls10 unchanged; capacitypositive/negative qua FRR/BF | Model chọn permit export và sửa đúng IPpeer |
| Candidate cuối | Guard/syntax/scopePASS | 5grader chính hashkhôngđổi; full lab chưa chạy | BFcoverageE cònpredictedfailures; chưafullpass |

[Summary/hashes](../../results/bgp-inline-policy-20261122/summary.json). Không
thay primary hoặc promote method mới; full lab/root và freshhost/demo còn riêng.


### Cập nhật22/11 — kết quả full lab inline và import diagnostic

| Phần | Chức năng | Tính đúng công cụ | Hiệu quả model |
|---|---|---|---|
| Full lab inline | Đã chạy,restorePASS |14sessionsEstablished,FIBstable,H3prefixfail,2disagreements giữ | Chưa fullpass; BGP01exporttester n/a |
| Native import feedback | Đã triển khai và thử |151BGPtests,qualifiedIRcut+nativeRIB |1repair trảexactparent;0gain |
| Causal controls |3manualofflinecontrols riêng |Táchimportvàcoverage;bothBFpass |Không phải modeloutput,không tính selfrepair |

[Review/hashes](../../results/bgp-inline-native-review-20261122/summary.json).
Không yêu cầu chạy lạicampaign/lab đãđóng, không thay sốliệugốc.


### Cập nhật24/11 — rule-edit partial repair

| Phần | Chức năng đã triển khai | Tính đúng công cụ | Hiệu quả model đo được |
|---|---|---|---|
| Peer-local prefix rule edit | Có, không tạo missingpeer/rule, bảo toàn sharedpolicy |155BGPtests; controlbyte-exact; graderchínhkhôngđổi |7B tự chọn đúng2importH3permit |
| Candidate mới | Guard/syntax/scopePASS |5BFqueryH3PASS, BFoverallE còncoverage/H2/traffic |Partialrepair trên1devcase; labmới chưa chạy, chưafullpass |

[Evidence/hashes](../../results/bgp-rule-repair-20261124/summary.json).
Không thay sốliệugốc hoặc suy hiệuquả tổngquát. Full lab cần Terminal sudo.


### Cập nhật24/11 — native H3 repair đã nghiệm thu, aggregate chưapass

| Phần | Chức năng | Tính đúng công cụ | Hiệu quả model |
|---|---|---|---|
| Peer-ruleedit | Có,giữnguyênsharedpolicykhác |158BGPtests;graderchínhkhôngđổi |HaiimportH3 do modelchọn đãđược labxácnhậnPASS |
| Full lab candidate | Đãchạy/restorePASS |Syntax/scope/labPASS,5H3checksPASS |Nativefailure được sửa;BFvẫncoverageE/2disagreement |
| Coverageadaptation riêng | Cóscopeorigin-only |Eligibilitychặt,không tựsửaprefix |1callno-op,không cófullverifiedpassmới |

[Evidence/hashes](../../results/bgp-rule-native-pass-20261124/summary.json).
Giữsốliệugốc;khôngđặt thêmđiều kiện mọimodel/casephảipass.


## 2026-11-24 — đối chứng hybrid dev hoàn tất72/72

Đã audit117candidate calls,224427input/79426outputtoken,10695.649s API
(~178.3phút cộng thời gianAPI; không phải walltime campaign, không gồm tool).

| Method | Pass/24 | Fail | Environment error | Repaired pass |
|---|---:|---:|---:|---:|
| B1 |3|12|9|0|
| A1 |9|6|9|6|
| A2 |9|3|12|6|
| Tổng |21/72|21|30|12|

OSPF02: B1fail cả3repeat, A1sau2repair vàA2sau1repair fullpass cả3repeat.
Path02: B1fail cả3repeat,A1/A2sau1repair fullpass cả3repeat.12repair successes
thuộc2ca,không12ca độc lập. Initial+settings khớp từngca;A1literalFAIL đã
audit. Mọi fullpass có tất cả toolpass,không disagreement; evidence đầy đủ.

Static02: cú pháp sai, A1lặp,A2đếnECMPcoverage/disagreement. OSPF01: thiếu
IPinterface và cảnh báo parser đã review, giữE. Path01:A1lặp cú pháp;A2sửa
được cú pháp nhưng H2path/reachability vẫnfail rồilặp. BGP cả18trajectoryE;
BGP01A2 chỉinitial,3repaircall bị chặncontext12070+3072+64>12288. BGP02
cóexport H2fail cùngcoverage/disagreement,không đủ điều kiệnrepair của phiên
bản đãfreeze. Không xem E nhưpass/fail,không nội suy vòng chưa sinh.

Freeze/source/calibration hashes nguyênvẹn,restorepass,khônginflight/lock.
Campaign đã đóng,không chạyresume hoặc supervisor nữa. Primary288/216/B0
giữnguyên. Đây là composite7B dev,không thay score chính thức hay chứng minh
cải thiện BGP. CI theo ca có tối đa2ca/nhóm và bỏcặpE;không tổngquát hóa từ
3repeat deterministic. Reporter regression/breakage riêng vẫn cần hoàn thiện.

Receipt:`results/dev-hybrid-completed-20261124/summary.json`. Phiên bản tiếp
theo phải táchrun/method: thu gọn feedback theo token thực, phân biệt parser
warning do config với hạ tầng bằng calibration, giữ trường interface public
trong outputcontract thống nhất. Chưa đổi bất cứ phương pháp/grader nào ở
bước nghiệm thu này;không tự sinh lại trajectory đã xem.


## 2026-11-24 — feedback gọn và controls parser sau campaign

Không đổi campaign72/72, primary288/216/B0 hoặc grader. Triển khai opt-in
`compact-observed-feedback-v2`: chỉ gửi current IR một lần, bỏ raw-output
trùng lặp; tối đa3finding gốc, giới hạn observation có nhãn thu gọn, không
gửi lại topology/evidence paths trong mỗi lỗi. A1literalFAIL,B1khôngfeedback.
Schema repair/model7B/digest/options giữ như phiên bản trước.3unit tests đạt.

| Ca | Input mới | Context12288, reserve3072+64 | Một call mới |
|---|---:|---|---|
| BGP01 |5314 (cũ12070)|Đủ budget|JSONschema đạt; duplicate originated prefix|
| BGP02 |4890|Đủ budget|JSONschema đạt; duplicate originated prefix|

Hai call thực5314/495 và4890/123input/output token;91.590s và26.875s API.
Model chọn add_origin_prefix cho prefix đã tồn tại trong parent. Validator
từ chối nguyên transaction, không tự bỏ action hoặc chuyển add thành remove.
Vì vậy khâu context đã xử lý được, nhưng chưa tạo candidate hợp lệ hoặc
fullpass mới. Không replay lab cho invalid transaction. Cần phân biệt rõ
unsupported origin đang tồn tại với missing prefix trong feedback kế tiếp;
không xem wording này là đã được model chứng minh hiệu quả.

Bốn controls offline,khôngLLM/không native topology mutation,đềuFRR parser
vàdaemon-load pass. Chỉ thay thứ tự block,giữ multiset câu lệnh:

| Control | Batfish | Parser finding |
|---|---|---:|
| Model original,thiếuIP |environment_error|2|
| Model interfaces first,vẫnthiếuIP |fail|0|
| Reference original |pass|0|
| Reference router first |environment_error|2|

Kết quả chứng minh tính nhạy thứ tự của pinned Batfish parser trong4control;
không chứng minh native routing tương đương phổ quát. Hết warning không làm
model config đúng, vì IP vẫn thiếu. Chưa đổi classification/grader; adapter
hoặc chuẩn hoá mới phải version riêng và calibration trước khi dùng.

Code:`src/a1_intent_routing/compact_feedback.py`,
`ops/probe_compact_feedback.py`,`ops/check_ospf_parser_order.py`.
Artifact:`runs/compact-feedback-dev-20261124-01`,
`runs/ospf-parser-order-controls-20261124-01`. Không chạy lại các run này.
Receipt:`results/compact-feedback-and-parser-controls-20261124/summary.json`.
Staging7path cũ được giữ;khôngcommit/push. Không cần lệnh sudo ở bước này
vì chưa có candidate mới đủ điều kiện full-lab. Chưa sẵn sàng nộp.


## 2026-11-24 — feedback v3 và projection khai báo interface

Phiên bản thử nghiệm mới, giữ nguyên toàn bộ primary, campaign72/72 và grader
mặc định. Feedback ghi rõ các prefix coverage **đang tồn tại**, không phải
prefix thiếu; lỗi sender export gắn đúng router/peer/policy dựa trên binding
trong current IR. Không suy ra quyết định permit/deny hoặc di chuyển origin
cho model. A1 vẫn chỉ nhận FAIL. Sáu test đạt. Hai call7B/settings cũ được
định trước, không gọi lại diagnostic v2 đã thất bại.

| Diagnostic | Input/output token | API giây | Kết quả thực tế |
|---|---|---:|---|
| BGP01 |5596/464|82.489|IR hợp lệ; thay đổi quyết định; syntax/scope/Batfish pass; chưa native lab|
| BGP02 |5120/199|33.035|IR hợp lệ; sửa3export binding; syntax/scope pass; Batfish còn coverage E và lỗi routing|

BGP01: model chọn15remove_origin_prefix, giữ H1 ởR1,H2 ởR4,H3 ởR6, transit
không originate LAN không nối trực tiếp. Client chỉ áp đúng raw action list,
không bỏ statement thay model. Không còn duplicate-prefix ở hai diagnostic.
BGP02: model đặt policy deny H2/defaultdeny cho3peer, còn khả năng chặn cả
traffic cần permit và chưa xử lý origination coverage. Không tuyên bố đã sửa
xong BGP02 hoặc fullpass mới. Raw/IR/config/payload đều giữ riêng.

Projection opt-in `frr-ospf-forward-interface-declarations-v1` chỉ thêm stub
`interface NAME`/`exit` ở đầu cho passive-interface được tham chiếu trước
**chính khai báo interface có sẵn ở phần sau candidate**. Không lấy tên/địa
chỉ từ topology/oracle, không thêm IP, không đổi policy hay thứ tự câu lệnh
gốc. Mỗi config có provenance. Interface chưa từng khai báo không được suy ra.

Calibration offline5/5: model gốc/projected vẫn fail routing do thiếuIP, hai
reference sau projection pass, undefined eth9 vẫn environment_error. Cả5
đều qua FRR parser/daemon-load. Đây chưa phải chứng minh native routing tương
đương, chưa thay snapshot adapter hoặc verdict cũ.

Đã chuẩn bị replay native6entry:4control trước/sau projection (model/reference)
và cả2candidate model hợp lệ. Plan kiểm raw response→wire→IR→rendered FRR
byte-exact, source/config hashes; giữ negative results. Kiểm chứng yêu cầu
sudo mật khẩu nên chưa chạy tại bước này:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_projection_diagnostics.sh
```

Lệnh không gọi model; có health/log/result/state/restore. Control sai hoặc
candidate gặp environment/disagreement chưa đạt đều dừng. Entry đã hoàn tất
không chạy lại. Stop/status:

```bash
bash ops/run_projection_diagnostics.sh stop
bash ops/run_projection_diagnostics.sh status
# Sau dừng sạch (không inflight, restore pass, tiến trình đã thoát):
bash ops/run_projection_diagnostics.sh resume
```

Mất điện giữa entry giữ inflight để audit, không tự retry hoặc xóa marker.
Nếu control chưa đạt, review trước khi resume. Restore trong state này là
của replay mới; không dùng state campaign cũ để suy an toàn tắt máy.

Evidence:`results/feedback-v3-projection-20261124/summary.json`; raw runs:
`runs/compact-feedback-v3-dev-20261124-01`,
`runs/ospf-interface-projection-controls-20261124-01`,
`runs/feedback-projection-native-20261124-01`. Native replay hiện0/6; chưa có
fullpass mới, chưa chọn/freeze phương pháp cho72trial khác hoặc eval.


## 2026-11-24 — native replay hoàn tất: BGP01 full verified pass

Đã audit đủ6entry,4control đúng expected,422evidence artifacts tồn tại/hash
đã lưu. Restore pass,không inflight. Grader mặc định và campaign72/primary
giữ nguyên.

| Entry | Syntax/scope | Native | Batfish | Kết luận |
|---|---|---|---|---|
| Model OSPF source |pass|fail|E|Control đúng|
| Model OSPF projected |pass|fail|fail|Không cứu cấu hình thiếuIP|
| Reference router-first source |pass|pass|E|Control đúng|
| Reference router-first projected |pass|pass|pass|Native giữ nguyên; parser được xử lý|
| BGP01 v3 model |pass|pass|pass|Full verified pass,0disagreement|
| BGP02 v3 model |pass|fail|E|Còn policy/coverage; giữ nguyên E|

Hai cặp OSPF trước/sau có vector trạng thái native checks và địa chỉ interface
giống nhau. Đây là kiểm chứng trong controls đã chọn, chưa chứng minh phổ
quát mọi cú pháp hoặc cho phép đổi snapshot adapter mặc định. Undefined
interface vẫn giữ E ở calibration offline.

BGP01: toàn bộ required assertions pass,không errors/disagreements. Tool
sender-export pass ở nhánh not-applicable vì ca này không yêu cầu deny-export;
không khai đã đo export filtering cho ca này. Đây là coverage adaptation:
parent đã native pass nhưng Batfish E; model tự chọn15remove_origin_prefix
để chuyển sang representation được mô hình hóa, giữ LAN announcements tại
các router nối trực tiếp. Không xem parent là sai FRR và không cộng diagnostic
vào score72. Có đầy đủ raw→wire→IR→config provenance.

BGP02 mới chỉ sửa3peer export binding, còn leak H2 tại R3/R4/R5/R6; policy
đã sửa có defaultdeny nên có thể chặn cảprefix khác. BF còn nonconnected
origination coverage và nhiều bất đồng với lab. Chưa full pass. Bước tiếp:
feedback gộp đủ các peer còn lỗi, phân biệt deny H2 với việc giữ traffic cần
permit, rồi đo thêm trong run/version riêng; không đổi verdict cũ.

[Proof](../../results/projection-native-completed-20261124/summary.json)
(đường dẫn tính từ docs/phases; xem cùng file tại results/ khi đọc mục khác).
Replay `runs/feedback-projection-native-20261124-01` đã6/6,không cần chạy lại.
Chưa chọn/freeze phương pháp mới cho8dev hoặc mở rộng sang eval.


## 2026-11-24 — BGP02: đợt v4–v6 đã chạy, chưa đạt

Đã thực thi3call7B local có giới hạn, settings/digest/context12288 và output
3072 giữ nguyên. Input từngcall7028/6344/6977token đều preflight đạt và token
API khớp. Tổng20349input/1457outputtoken,305.269giâyAPI; không có retry ẩn.

| Run | Feedback thực tế | Kết quả |
|---|---|---|
| grouped-feedback v4 |Đủ11peer lỗi,14binding đã đo và15origin statements|IRmaterialize/syntax/scope đạt; mọi export policy thành deny; BFvẫnE|
| policy-cut v5 |28testRoutePolicies đo trên candidate v4|Model addprefix đã có,validator từ chối nguyên transaction|
| rejected-transaction v6 |Rawtransaction v5+lỗi duplicate+13precondition observations|Model vẫn addprefix đã có; validator từ chối|

Probe dùng đúng Export_Policy từ bgpPeerConfiguration,chiềuOUT,routeH1/H3:
28/28DENY. Không lấy RIB nhận vắng mặt làm bằng chứng export. Đây là phép đo
policy trên route đầu vào,không thay native advertised-routes/full reachability.
Public guard hiện có xác nhận v4 all_export_blocked cho H1/H3; BGP01fullpass
candidate vẫn guardpass. Lỗi v4 vì thế không chỉ là coverage Batfish.

Bốn unit tests mới đạt(grouped feedback2,policycut2). V6tái hiện đúng lỗi
validator trên cùng validparent; toàn bộ transaction bị rollback, không tự
bỏ action hoặc đổi add→remove. Lượt invalid không có config mới đủ điều kiện
replay. Đợt kết thúc sau3call như đã chốt,không mở thêm nhánh sinh.

Không yêu cầu sudo ở bước này. Hai launcher native nháp chưa dùng đã rà
tham chiếu rồi đưa vào archive cục bộ:
`runs/bgp02-bounded-remediation-20261124/unused-launchers`. Không xóa hồ sơ
gốc hoặc thay input để lấy pass. BGP01v3fullpass và4projection native controls
đã nghiệm thu giữ nguyên; campaign72,primary288/216,B0 không đổi.

Receipt:`results/bgp02-bounded-remediation-20261124/summary.json`;
handoff tối thiểu:`results/bgp02-bounded-remediation-20261124/handoff.json`.
Handoff có payload/raw/IR/version/options và observed/expected,không yêu cầu
lặp lại controls đã đóng. BGP02phương pháp hiện tại vẫn chưa đạt; chưa chọn
phương pháp mới hoặc cập nhật điểm chính thức.


## 2026-11-25 — BGP02: sửa một policy bằng4B, đang chờ native

Đã triển khai hai codec opt-in: bảng policy/originate đầy đủ và thay một
policy object theo ID. Renderer không tự chọn default, prefix hoặc permit/deny.
ASNs, peers, activation, bindings giữ từ parent model đã kiểm chứng; không
lấy reference/oracle làm base. Đây là sửa theo giai đoạn trên parent có
peering hợp lệ, chưa phải phương pháp sinh mới toàn bộ mạng.

Đã chạy sáu call, ghi riêng mọi kết quả âm:

| Diagnostic | Kết quả |
|---|---|
|7B bảng đầy đủ +feedback cũ|Sao chép quyết định sai; không đổi ngữ nghĩa|
|7B fresh intent Việt|Originate cả3LAN trên mọirouter, exportpermitH2; BFcoverageE|
|7B fresh public-spec|Cùng ngữ nghĩa sai với bản Việt; không gộp thành tiếngAnh|
|4B fresh, cùng payload/schema/settings với7B ngoài model|Chọn connectedorigins đúng; exportdefaultdeny làm H1/H3fail|
|4B sửa bảng bằng publicguard|No-op; giữ fail|
|4B sửa một policy với vị trí lỗi+2mapped policyqueries|Model đổi đúng một policy; syntax/scope/Batfish pass46/46|

Hai phép đo OUT policy hiện tại choH1/H3 đềuDENY. IRtrace định vị chúng rơi
vào default của policy dùng bởi14exportbindings; trace chỉ giải thích trong
tập con, không thay native hoặc Batfish. Model trả object mới với permitH1,
permitH3,denyH2,defaultpermit. Client áp nguyên object; mọi device/peer/origin
object giữ byte-value bằng parent. Payload/model/digest/token/time đã lưu.
Sáu call không phải một benchmarkA2 đãfreeze; outputcontract thay giữa các
giai đoạn, nên không quy hiệu quả chỉ cho feedback hoặc kết luận4B tốt hơn7B
tổng quát. Có3codec tests,2fresh-input tests,2single-policy tests đạt.

Native plan đã khóa hai candidate: initial4B fail và localizedrepair offline
pass. Intermediate no-op có renderedFRR byte-identical initial, được giữ
trong lineage/tokencost nhưng không replay cùng config hai lần. Đã đối chiếu
raw→wire→IR→FRR byte-exact cảhai. Không chọn kết quả tốt nhất để thay score.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_one_policy_4b_lab.sh
```

Lệnh0generation, cần Terminal sudo; chạy đủ fullgrader gồm sender-export và
restore. Initial fail là kết quả dự kiến, repair chưa được gọi fullpass trước
khi đo native. Có log/checkpoint; environment/disagreement mới dừng.

```bash
bash ops/run_one_policy_4b_lab.sh stop
bash ops/run_one_policy_4b_lab.sh status
# Chỉ resume sau dừng sạch, restore pass và không inflight:
bash ops/run_one_policy_4b_lab.sh resume
```

Mất điện giữ inflight để audit, không tự sinh/replay lại. Native hiện0/2.
Campaign72/primary/B0 và grader vẫn nguyên.
Receipt:`results/bgp02-policy-object-progress-20261125/summary.json`; native
plan:`runs/bgp02-one-policy-native-20261125-01/plan.json`. Không chạy lại
các diagnostic đã cósummary. Chưa chọn/freeze phương pháp cho eval.


## 2026-11-25 — BGP02 4B: initial fail → localized repair full pass

Đã nghiệm thu native replay2/2. Initial fail cả lab và Batfish (export H2 đã
đạt nhưng chặn cả H1/H3). Sau model thay một policy, tất cả5tool pass:
syntax18checks, scope20, native68, Batfish46, sender-export29 =181/181.
Không có error/disagreement; restore pass,không inflight. Đã audit260đường
dẫn evidence và lưu hash cùng raw-model lineage.

H2 vẫn có tại origin R4 (tránh kiểm tra vắng mặt rỗng), không được quảng bá
trên14/14chiều eBGP. Hai assertion policy OUT tại origin đềuDENY;12policy
probe ở non-origin chỉ là diagnostic,không khai chúng thành assertion cấm
export bắt buộc. Đây là bằng chứng sender-side,không dựa riêng vào RIB nhận.

Model tự trả policy mới: permitH1/H3,denyH2,defaultpermit. Client áp nguyên
object có ID do model chọn; device/peer/originate giữ nguyên. Validparent4B
đã chọn đúng connectedorigins. Chuỗi4B có3call thực:initial,full-table no-op,
localized-policy repair. No-op được giữ trong token/time; không được giấu hoặc
chấm lại thành pass. Source/raw→wire→IR→FRR đã kiểm byte-exact. Năm module
grader cốt lõi giữ nguyên hash so với proof lịch sử.

**Giới hạn:** một ca dev sửa theo giai đoạn; đổi outputcontract trước bước
localized repair. Không phải một quỹ đạo A2 của phương pháp đã freeze và
không thay score72/primary/B0. Peering/binding đầu vào từ parent model đã
kiểm chứng, không phải oracle/reference; chưa chứng minh sinh toàn mạng mới
hoặc model4B tốt hơn7B tổng quát.

Proof:`results/bgp02-4b-native-fullpass-20261125/proof.json`. Có thể xem lại
evidence mà không gọi model/lab:

```bash
python3 scripts/demo_bgp02_policy_repair.py --policy
```

Lệnh đã chạy kiểm chứng thành công. Cần raw artifacts local; source-only clone
không đủ. Đây là artifact replay,không thay fresh-host reproduction hay demo
live/video. Rootreplay `runs/bgp02-one-policy-native-20261125-01` đã hoàn tất,
không cần chạy lại. BGP01v3 vàBGP02staged4B đều đã có fullpass native riêng.
Phần còn lại là controller chung/version chốt,đối chứng dev đủ phạm vi và bộ
sản phẩm nộp; không tự đặt điều kiện mọi model/BGPcase phải pass.

## Controller thống nhất — cập nhật 2026-11-25

| Hạng mục | Đã triển khai chức năng | Đã kiểm chứng công cụ | Hiệu quả model đo được |
|---|---|---|---|
| BGP public-input B1/A1/A2 công bằng | Có, unified-public-bgp-v1; cùng initial/schema/settings,5repair | 8 unit/contract tests,10 guard controls;4 control lab cũ tái sử dụng đúng hash; cần health hiện tại | Chưa gọi model; chưa được tính là cải thiện |

[Receipt](../../results/unified-controller-readiness-20261125/summary.json).
Pilot6quỹ đạo chuẩn bị sẵn; không đổi verdict/điểm primary,không thay bằng
fullpass diagnostic BGP02. Điều kiện tiếp: chạy pilot với đủ mandatory tools,
audit âm tính/E/token/time, rồi quyết định đối chứng8dev; không yêu cầu mọi
ca phải pass để nghiệm thu chức năng.

## Pilot public-input 4B hoàn tất — 2026-11-25

Nguồn: `results/unified-controller-completed-20261125/summary.json`.
6/6quỹ đạo kết thúc:0pass/6fail/0environment_error;14call thực,4agent
dừng stagnated. Restore pass,không inflight. Không chạy resume run này.

14/14raw IR qua JSON Schema nhưng0/14qua materialization: model đặt prefix
vào peer.import/export thay vì ID policy đã khai báo. Ví dụ tham chiếu
`192.168.1.0/24`,trong khi ID khai báo là `policy-192-168-1-0-24`.
Chưa render FRR, chưa chạy syntax/daemon/Batfish/lab/export cho candidate;
các gate đó unavailable,không phải14lượt FRR fail. Không có sửa thành công.

A2 nhận lỗi thật nhưng chỉ `Undefined policy ID`: controller chuyển
PlanError thành str và làm mất thuộc tính path. Vì vậy chưa đánh giá được
hiệu quả feedback định vị trên lỗi này. Schema pass không kiểm cross-reference.
Model cũng originate prefix trên transit không nối trực tiếp; chưa đi tới
coverage/verifier để kết luận hành vi của các quyết định đó.

Bước tiếp: phiên bản riêng giữ path/router/peer/direction/observed và tập
ID thực do model khai báo trong lỗi cross-reference A2; A1 vẫn chỉ FAIL.
Kiểm contract bằng fixture lỗi thật trước pilot mới, không tự ánh xạ prefix
sang ID hoặc sửa policy giúp model. Không rerun cùng phiên bản;không thay
verdict gốc hoặc nâng model giữa run. Đối chứng7B nếu làm phải có output,
manifest và bộ đếm context7B riêng. Chưa mở rộng72dev/eval.

## Nghiệm thu v2 feedback — 2026-11-30

| Hạng mục | Chức năng triển khai | Tính đúng công cụ đã kiểm | Hiệu quả model |
|---|---|---|---|
| A2 định vị lỗi ID policy | Có; giữ path/router/peer/direction, không tự sửa | 5test mới +8contract trên v2;14output thật định vị đúng/context đạt | Chưa đo;pilot mới0call |

[Evidence](../../results/unified-v2-feedback-20261130/summary.json).
Model4B/initial/schema/settings/renderer giữ nhưv1; chỉ đổi diagnostic A2.
Chưa thay score primary hoặc kết luận tốt hơn.

## V2 public-input: pilot âm tính hoàn tất — 2026-11-30

6/6quỹ đạo,0pass/6fail/0E,14call,4agentstagnated. Restorepass,khônginflight.
14/14schema đúng nhưng0/14materialization:prefix vẫn bị dùng làm policyID.
Chưa tới syntax/daemon/Batfish/lab/export; không gọi đây là lỗi Batfish.
Đã kiểm payload thật:A2 có path/router/peer/direction/observed và IDkhai báo.
Hai ca có repair củaA1/A2 trả cùng plan dù messages khác nhau;do đó bản sửa
feedback vận hành đúng nhưng chưa có cải thiện hành vi model quan sát được.

Evidence:`results/unified-v2-completed-20261130/summary.json` gồm hash từng
vòng,đối chiếuv1,A1/A2 vàtoken/thời gian. Không chạy lại runv2,không mở rộng
72dev/eval hoặc tiếp tục thêm lời khuyên FRR vào prompt. Giữ kết quả âm.
Bước nghiên cứu hợp lý tiếp là outputcontract tránh tham chiếu ID tự do
(ví dụ policy inline theo peer) hoặc đối chứng7B riêng với cùng contract;
chọn một giả thuyết,kiểm codec bằngcontrols trước và chốt ngân sáchcall nhỏ.
Đây là phương pháp mới,nếu triển khai cầnversion/run riêng;không chuyển
prefix thànhID bằng heuristic để cứu candidate,không chọn verdict tốt giữa
v1/v2. Các fullpass diagnostic trước vẫn giữ phạm vi staged,parent đã có.

## Inline contract v3 — 2026-12-01

| Hạng mục | Chức năng đã triển khai | Kiểm chứng công cụ | Hiệu quả model |
|---|---|---|---|
| Policy inline full synthesis | Có,không cần ID tham chiếu,không dùng parent | 8tests/10offline codec controls;8native controls chờsudo | Chưa đo,0generation |

[Receipt](../../results/unified-inline-preparation-20261201/summary.json).
Không coi schema validity là syntax/fullpass;native calibration bắt buộc
trước freeze/pilot. Không thay score primary/B0.

## Inline v3 sau calibration — 2026-12-01

| Chức năng | Công cụ được kiểm chứng | Hiệu quả model |
|---|---|---|
| Public synthesis với policy peer-local đã triển khai | 8/8controls đạt:2fullpass positive,6lỗi gieo đúng target;restorepass,freeze hợp lệ | Chưa đo:0call mới |

[Receipt](../../results/unified-inline-calibrated-20261201/summary.json).
Pilot6quỹđạo là bước tiếp,không cần chạy lại calibration.

## Pilot inline v3 hoàn tất — 2026-12-01

6/6quỹđạo:0pass/6fail/0E,13modelcall,restorepass,khônginflight.
Evidence:`results/unified-inline-completed-20261201/summary.json`.
BGP01:7output đều done_reason=length,eval_count=3072;output bị cắt trước
materialization. Đây là giới hạn outputbudget thực tế,chưa là kết luận model
không sửa được routing. Contextfit trước call không chứng minh output đủ dài.

BGP02:6output hoàn chỉnh đều materialize được và có rendered syntax pass
(4lần kiểm mới,2record tái dùng verdict candidate giống). Không còn lỗi ID
policy. Native/Batfish/export chưa chạy vì necessaryguard bắt
all_local_imports_blocked đối với LAN cần nhận tại router transit.
Không gọi syntax rendered là rawFRR model hợp lệ,không gọi gatefail là
full-verifier run. Model có đổi output nhưng chưa sửa được lỗi mục tiêu.

13call mất khoảng103phút,57564input/34573outputtokens. Không chạy lại v3.
Bước kế tiếp phải tách hai nguyên nhân:kiểm outputbudget/contractsize cho
BGP01 trong phiên bản riêng;định vị import policy theo peer cho BGP02 dựa
trên IR thật. Không tự tăngbudget trong runđãkhóa,không sửa policy giúp model
và không mở rộng eval/72dev trước bằng chứng mới. Giữ kết quả âm và primary.

## Inline v4 readiness — 2026-12-05

| Chức năng triển khai | Kiểm chứng tính đúng công cụ | Hiệu quả model |
|---|---|---|
| Feedback import định vị và outputreserve4096 | 12tests;26payloadthật qua context;8nativecontrols tái dùng đúng hash vì codec/grader không đổi | Chưa đo,0call v4 |

[Receipt](../../results/unified-inline-v4-preparation-20261205/summary.json).
Hai delta phương pháp được ghi riêng;không sửa điểm/runv3/primary.

## Inline v4 hoàn tất sau resume — 2026-12-05

6/6quỹđạo,0pass/6fail/0E,13call. Đã giải quyết outputcutoff trong pilot:
13/13done_reason=stop,0length;v3 có7length.12/13materialize được và có
renderedsyntaxpass(count gồm reuse,không là12toolrun độc lập). Một output
BGP01A2round1 bị outputvalidator chặn. BGP01 thiếu originate H2/H3 vàchặn
export/import;BGP02 vẫn chặnimportLAN cần nhận. Không tới mandatoryfull
lab/Batfish/export;không quy lỗi cho các toolchưa chạy.4agentstagnated.
Restorepass,khônginflight,freeze hợp lệ. Không chạy lại runv4.

Evidence:`results/unified-inline-v4-completed-20261205/summary.json`.
Tăngoutputbudget xử lý được completeness quan sát;feedback định vị chưa
cải thiện fullpass. Chưa chứng minh tốt hơn tổng quát,không đổi primary.
Đóng pilot4B này với kết quả âm. Bước nghiên cứu tiếp nên đối chứng7B nhỏ
cùng contract/settings phù hợp/tokenizer7B,hoặc cô lập sửa một object do
model chọn từcandidate hiện tại;không mở thêm campaign6trajectory dài
hoặc tăngprompt liên tiếp trước tín hiệu từ diagnostic có giới hạn.

## Context/streaming đã tích hợp — 2026-12-05

| Đã triển khai | Kiểm chứng tính đúng | Hiệu quả model |
|---|---|---|
| Runnerv6:latestattempt,rootfeedback,streamingpartial,cancel/resume không retry | 45tests,1tokenlive transport smoke;8nativecontrols tái dùng đúnghash | 1routingdiagnostic timeoutE;chưa có kết luận mới |

[Evidence](../../results/evidence-aligned-integration-20261205/summary.json).
Native labfullpass model chưa được bổ sung trong đợt này,primary giữ nguyên.

## V6 và object diagnostic — 2026-12-06

| Chức năng đã triển khai | Đã kiểm chứng tính đúng công cụ | Hiệu quả model |
|---|---|---|
| Streaming/contextalignmentv6 | Hash/actualpayloadpass,restorepass;11callkhôngmất dữ liệu | 5F/1E,0fullpass |
| Objectedit/atomic-v2 opt-in | 63regressiontests;rejectduplicate trên outputthật;chưacalibratecodec mới native | 4B/7B mỗi1diagnostic chưađạt;atomicv2chưachạy model |

[Paired proof](../../results/observed-object-repair-pair-20261206/summary.json).
Không tăng điểmprimary hoặc suy ra7Btốt hơn từmộtcadifferentfamily.

## Experimental pre/post acceptance — 2026-12-06

| Chức năng triển khai | Tính đúng đã kiểm | Hiệu quả model |
|---|---|---|
| Atomic/binding/preservationgate;pairedfeedbackpilot | 77unit/contracttests,historical181checkpatch accepted,observed inverse-flowregression rejected;2nativecontrols cònchờsudo | Chưa đo:0modelcallstudy;mộtparent/max4call đãchốt |

[Receipt](../../results/patch-contract-study-20261206/readiness.json).
Khôngthay primary hoặcprotocolB0/B1/A1/A2;candidatepromotionkhông đồngnghĩa
fullpass,gradinghiệnhànhgiữnguyên.

## Pre/post pilot measured — 2026-12-06

| Chức năng | Kiểm chứng tính đúng | Hiệu quả model đo được |
|---|---|---|
| Atomic+pre/post promotion,parent giữ nguyên khi reject |2nativecontrolsđạt;knownsuccessaccepted;deny-all27regressionsrejected;3proposalreplayhashkhớp |Control1/1fullpass;Treatment0/2proposal(no-progress,cycle);1parent/1repeat |

[Proof](../../results/patch-contract-study-20261206/completed.json).
181graderchecks pass,145passedchecks đượcgiữ,0disagreement,restorepass.
Đạt chức năngrepair từcalibrationparent;chưachứngminhfreshsynthesis hay
feedbackmới vượtcontrol,khôngđổiđiểmprimary hoặc mặcđịnh.


## BGP02 staged model diagnostic — đã kiểm native 2026-12-07

| Chức năng đã triển khai | Tính đúng công cụ đã kiểm | Hiệu quả model đo được |
|---|---|---|
| Publicpredicate/completepolicytable/sourcechoice→atomic-v2→fullgrader+prepost;checkpointdiagnosticriêng |146tests;FRR/Batfish/native/exportđồngthuận;targetidentitybridgecalibratedactualDENY,PERMIT/Enegativecontrols;restorepass |1seen-devBGP02candidatefullverifiedpass;29targetsF→P,0regression/insufficient;3diagnosticmodelcallsincl1negativeoriginattempt |

[Proof](../../results/bgp-staged-model-20261207/completed.json). Giữ riêngmethod/
inputmode/stages;đâykhôngphải scoreprimary/frozenA2,Vietnameseend-to-end hoặc
khẳngđịnhtổngquátmọicase/model. Chưa nghiệmthuđốichứng8dev/fresh-host/toànbộ
bộnộp. KhôngthêmyêucầubắtbuộcmọiBGP02modelphải100%pass.


## 2026-12-07 — Fresh-choice structured dev (phần mở rộng)

| Hạng mục | Đã triển khai chức năng | Đã kiểm chứng tính đúng công cụ | Hiệu quả model đo được |
|---|---|---|---|
| Fresh IR→atomic-v2→pre/post trên controller8dev | Có; cùng initial/model/options, B1 một lần, A1/A2 ≤5 sửa; checkpoint và recover | 76 unit/contract/regression tests;16 control cũ config/source/evidence khớp, đã freeze; health hiện tại cần tại launch | Chưa gọi model trong campaign mới; chưa có fresh full pass mới để kết luận |

[Receipt](../../results/fresh-choice-dev-20261207/controller-readiness.json) ·
[Lệnh và giới hạn](../phases/bgp-plan-study-20261120.md).
Đây là hybrid structured dev mở rộng, không thay primary, SyNET hay Vietnamese.
