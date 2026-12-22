## BGP lab19entry vàadapterv5 hoàn tất — 2026-11-18

4P/13F/2E, gồm8control đúng kỳ vọng; không BGPmodelpass mới. Pairedcontrast xác nhận nonconnectednetworkorigination tái hiện2disagreements. Thêmcoverageguardv5, không đổiquery/candidate;14savedconfigs re-evaluation ghépđúnglabhash,8controlsstable,2F→E do coverage,khôngpassmới. PairingprefixIDs đã kiểm lại, khôngdropbấtđồng.177core+18ops tests đạt. Primary216/288giữ nguyên; không rerunoldlauncher.

[Audit vàphần còn mở](phases/bgp-semantic-calibration-completed-20261118.md).

## BGP completion work — 2026-11-18

Đã chạy12candidatecalls+1preflight trongđợt này, giữ mọi kết quả âm:7B2BGPinitialfail vàcác nhánh repair chưa đạt. Thêmopt-incontextcompiler vàread-onlypolicytrace;4controls offlineđạt, không thaygrader/defaultpipeline.175core+17ops tests đạt;175khácmodel/lab success. Hai plan19entrylab đãprepare/check, khônggeneration; cầnTerminalsudo. README/report8trang/slides10trang cập nhật, stagedindexkhôngđổi.

[Thay đổi, bằng chứng, lệnh lab và sáu đầu việc](phases/bgp-completion-work-20261118.md).

## Routing remediation lab hoàn tất — 2026-11-18

4/4control đạt đúng kỳ vọng;3/3static modelcandidate fullpass,0disagreement; gồm1saved-errorrepair. BGP01tái hiện2disagreement và vẫn cólỗi prefix hai tool cùng thấy. Restore2exit0,0modelcalls trong lab. Audit rawmodel/configbyteequal, tool/path evidence vàfreeze đạt; giữ giới hạn diagnostic publicviewchange, không tính thànhA2benchmark. [Kết quả vàphần còn mở](phases/routing-remediation-completed-20261118.md).

## Sửa lỗi health check tự tranh khóa — 2026-11-18

Lượt lab bị chặn trước candidate đầu tiên: controller giữexperiment.lock rồi child batfish_health --start tự xin cùng khóa. Đây là lỗi orchestration, không phải model/lab verdict hoặc bằng chứng có runner khác.0candidate/0modelcall; restore2/2exit0. Đã đổi sang --query không xin khóa dưới parentlock; không bỏ khóa và không tắt kiểm chứng. Fixture dùng subprocess/flock tái hiện trước/sau và queryBatfish thật dưới parentlock đều đạt.168core+13ops tests đạt.

Giữ nguyên run/plan lỗi. Recovery02 giữ cả8entries/candidate/grader, chỉ cập nhật hash controller kèm incident provenance. Prepare/check đạt. Cần nghiệm thu lab thật:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python ops/run_routing_remediation_lab.py run --out runs/routing-remediation-lab-20261118-02
```

[Audit/test/evidence](../results/remediation-lock-fix-20261118/summary.json). Không dùng lại thư mục replay cũ hoặc xóa lockfile để vượt khóa.

## Static endpoint view qua offline gate — 2026-11-18

10diagnostic model calls đã hoàn tất và giữ cảnegative. Candidate-facts/fullregeneration vàliteral-edits chưa sửa được lỗi; endpointview mới giúpstatic01initial/repair vàstatic02initial cùng syntax/scope/BFpass. Chưa fullpass vìlab_not_run. Chỉ thaypublicgraph choinitial, khôngđổi model/options/systemprompt hoặc đưaoracle.168tests đạt. Prepare/check8entry rootlabđạt; chưa sửagrader/adapter, BGP02 còn mở.

[Lệnh lab, bằng chứng vàgiới hạn](phases/candidate-facts-remediation-20261118.md).

## Khắc phục feedback bằng candidate facts — 2026-11-18

Đã thêm chẩn đoán literal candidate/public topology, hai diagnostic request mới được source/hash/contextcheck, giữ batch72 cũ.166tests đạt. Đang chạy model thật; static vòng đầu sửa được R1 nhưng chiều vềR2 cònfail. BGP01 adapter chưa thay vì nguyên nhân bất đồng chưa chứng minh. [Phạm vi và kiểm chứng](phases/candidate-facts-remediation-20261118.md).

## Batch task-aware hoàn tất — 2026-11-18

72/72lượt:45pass/23fail/4environment_error; B1/A1/A2 đều15/24pass, chưa có lợi ích tự sửa trong batch.145calls,6758evidencefile audit không thiếu; freeze/sourcecheck đạt. Wi-Fi route đổi gây1error;3A2BGP01 có bất đồng lab/Batfish. Giữ nguyên primary và kết quả âm tính. [Báo cáo/nguyên nhân/bước tiếp](phases/task-aware-dev-results-20261118.md).

## Readiness hoàn tất; đã khóa đối chứng dev — 2026-11-18

8/8 reference pass (reuse đúng hash workflow02), 8/8 fault bị phát hiện ở cả Batfish/lab; restore pass. Audit evidence và source đã kiểm tra. Đã chuẩn bị 72 lượt dev mới với cùng request ban đầu trên từng ca cho B1/A1/A2; chưa gọi model. 164 unit/contract +11 ops test đạt, source-only package checks đạt. Grader/input không đổi; delta generator/feedback được lưu riêng trong freeze. Không thay primary; chưa sẵn sàng nộp.

[Chi tiết và lệnh chạy/dừng/resume](phases/task-aware-dev-20261118.md).

## Readiness8reference đạt; sửa freeze runtime trước8fault — 2026-11-17

Workflow02 chạy8/8referencefullpass,restore0/0;chặn doContainerlab runtime
.state.clab.yaml/topology-data.json bịfreeze nhưsource. Đã sửa collector chỉ
loại labs/clab-*;pins/templates/startup vẫn giữhash. Auditgrade/inputkhôngđổi,
reuse8reference/477evidencefile,prepare/check03đạt. 11ops tests đạt.
Faultstagechưachạy,modelcalls0;không sửaoldplan hoặc giả làreadinesshoàntất.

[Nguyên nhân,audit vàlệnh tiếp](phases/readiness-runtime-freeze-fix-20261117.md).

## BGP02 đã kết thúc đủ ngân sách — 2026-11-17

Vòng3sửa lạiASN;4/5lặp nguyênconfig,policy vẫnfail. Chốt6modelcalls/5repairs,
38737input/11068output,2235.28giâyHTTP. Endpointfail0bấtđồng bằngfinalBF+
savedlab đúngconfig/hash;khônglab/model mới. Không mởvòng6,primarygiữnguyên.
Đãchuẩn bịreadiness8reference+8faults,zeroLLM,sourcefreeze/checkđạt.
158unit/contract và10ops tests đạt. BGP01proof fullpass vẫn nguyên.

[Kết quả,proof vàlệnh readiness](phases/bgp-budget-completed-and-dev-readiness-20261117.md).

## BGP02 vòng2 chưa sửa policy, thêm regression ASN — 2026-11-17

Model giữ5prefixH2violations vàđổi R5peerAS65006→60006. 0P/1F/0E vòng2.
Đã bổsungscopecheck publicpeerASNv2,calibration6/6đạt;khôngđổiprimary.
Chuẩn bịbatch tựchạy tốiđa3vòngcònlại(3–5),actualfeedbackmỗivòng,freeze và
resume chỉresponsehoàntất. Không sinh lạiBGP01 đãfullpass.

[Review,versiondelta,impact vàlệnh tiếp](phases/bgp-round2-review-and-finish-budget-20261117.md).

## BGP01 đã tự sửa full pass thật — 2026-11-17

V9syntaxfail→FRRcontextfeedback→modelrepair→syntax/scope/BF/lab pass.
BGP02syntaxđãsửa nhưngcòn5prefixH2leak;lab/BF thốngnhất,restorepass.
Proof103file/hash/raw đãxácminh;thêm CLIreplaydemo khônggeneration.
Chuẩn bịchỉBGP02vòng2,cùnginitial/settings,latestassistant+labfeedback,
khôngsinh lạiBGP01. Source sạch157tests+validator/CLI và4ops tests đạt.

[Proof, kết quả vàlệnh tiếp](phases/bgp-context-repair-fullpass-20261117.md).

## Model đã sửa syntax BGP trên cả hai ca — 2026-11-17

Contextfeedback repair:2/2syntaxpass;BGP01syntax/scope/BFpass chờlab;
BGP02BFfail5prefixH2leak. Raw/config/request/sourcehash đãxácminh,không
counterfactual nào tính làmodeloutput. Đãkhóa cảhai candidate cho lab,không
cầnsinh lại. Chưa tínhfullpass hoặc cậpnhậtprimary.

[Kết quả, proof và lệnh lab](phases/bgp-context-repair-results-20261117.md).

## V9 lỗi context, không phải lỗi hạ tầng — 2026-11-17

Cảhai candidate syntaxfail do remote-as đặt trongAF. Counterfactual riêng
chỉdịch đúngcác dòngđó:ca1quaoffline,ca2cònleakH2. Không tính làmodelrepair.
Đã thêmfeedback context cóFRRevidence,kiểmcandidate/sourcehash vàchuẩn bị
lượt sửa thật từv9,giữprompt/model/options,khônggửi bảnsaocorrectedcho model.

[Phân tích, bảngv6–v9 vàlệnh tiếp](phases/bgp-v9-review-and-context-feedback-20261117.md).

## Fresh regeneration đã sửa map nhưng còn parser/policy — 2026-11-17

BGP02 qua syntax vàscope;Batfish env vì no bgp deterministic-med,không phải
service outage. Config còn chặnLANH3 cầnkết nối;giữwarning vànegative. Đã
kiểm2independentcontrols cho route-map deny/permit sequence bằngFRR/BF,
chuẩn bịv9chỉđổi systemprompt,cùngpublicinput/model/optionsv8. Không lab.

[Review và lệnh tiếp đã kiểm](phases/fresh-regeneration-review-and-v9-20261117.md).

## Hai lượt sửa calibrated feedback đã hoàn tất — 2026-11-17

0P/2F/0E: BGP01 bổ sung map nhưng lọc sai các LAN cần thiết; BGP02 vẫn thiếu
map trên sáu router. Context đủ, response bình thường, không cần lab cho hai
candidate fail. Metric/raw được giữ. Đã chuẩn bị một diagnostic regeneration
BGP02 riêng, bỏ assistant config sai cũ, giữ public input và lỗi FRR thật.

[Kết quả và lệnh tiếp](phases/calibrated-policy-repair-20261117.md).

## Sửa gate route-map thiếu và dừng replay — 2026-11-17

Incident v8:FRR load exit0 dù route-map chưa định nghĩa;lab0prefix/BFv3pass,
17bất đồng,restorepass. Đã sửa syntax gate theo final running-config, adapter
coverage guard v4 và stop-reason không traceback chung. Calibration12/12 thật
đạt,6BF checks đúng kỳ vọng. Không cần chạy lại plan cũ;primary giữ nguyên.

[Nguyên nhân, version, calibration và impact](phases/policy-reference-guard-20261117.md).

## Chốt dev v7/v8 và sửa resume — 2026-11-17

V7: cả hai BF fail, không chọn. V8: BGP01 qua syntax/scope/BF; BGP02 BF fail,
config tham chiếu route-map chưa được định nghĩa. Chưa full pass v8, chuẩn bị
lab để nghiệm thu và đối chiếu semantics. Giữ toàn bộ raw/negative và primary.
143 tests + validator/CLI source sạch đạt; 4 ops tests đạt. Đã sửa resume giữ
custom generation timeout, gồm legacy fallback và chặn giá trị sai.

[V8/evidence/lệnh Terminal](phases/bgp-host-lans-v8-20261117.md).

## Dev v7 âm tính, v8 đang đo — 2026-11-17

V7 khôngđạt:2/2BFfail,giữcandidatevàmetrics,không chọnlàmdefault.
Đãsửa biểudiễn publichostLANfacts đểngăn nhầmLANlocal/remote trongv8;
khôngoracle,khôngrewritemodelconfig. Hai devBGP đangsinh/settingsgiữnguyên.

[Evidence v7](../results/bgp-policy-v7-20261117/summary.json) ·
[V8 và điều kiện nghiệmthu](phases/bgp-host-lans-v8-20261117.md).

## Tiếp tục cải thiện có đối chứng — 2026-11-17

Theo yêu cầu tiếp tục hoàn thiện, đã mởv7 policy trênhaiBGPdev:chỉsystemprompt
đổi sovớiv6,cùngpeerfacts/model/options. Chưa chọndefault,khôngđổiprimary.
142tests/validator/CLI từsourcecopy sạch đạt;đangđo model/thực nghiệm.

[Thiết kế và điều kiện đạt](phases/bgp-policy-v7-20261117.md).

## Chốt kết quả BGP v6 và tự sửa — 2026-11-17

Lab v6:BGP01 fullpass,BGP02 failprefix,0env/0disagreement,restorepass.
Đã đo hai nhánh sửa riêng từ cùngBGP02 initialcandidate:structured-errors-v1
vàexplicit-repair-v2,không phải hai vòng liên tiếp. Cảhai trả nguyên6config,
BF còn5vi phạm prefix;syntax/scopepass. Không gọi làtựsửathànhcông, không
chạy lab thêm cho candidatefail. DefaultA2/v1 vàprimary khôngđổi.
142unit/contract+validator32case+CLI từsourcecopy sạch đạt;3ops tests đạt.

[Lab](../results/bgp-peer-v6-20261117/lab-summary.json) ·
[Đối chiếu feedback](../results/bgp-peer-v6-20261117/repair-feedback-comparison.json).

## BGP v6 đã có full lab pass — 2026-11-17

Replay đủ2candidate: BGP01 fullpass, BGP02 fail leakprefixH2 trên5router;
lab/BF thống nhất,0environmenterror,restorepass. Config khớp hash model.
Đang sửa riêng BGP02 một vòng A2 vớiinitialprompt/settingsv6 giữ nguyên.
Không gọi fullpass củainitial BGP01 là thành công tự sửa; đây là diagnostic
hai ca dev, không fullcampaign hayholdout. Defaultv1/primary giữ nguyên.

[Bằng chứng](../results/bgp-peer-v6-20261117/lab-summary.json).

## Cải thiện BGP — 2026-11-17

Đã thêm peer facts từ topology/ASN công khai vàrecipev6 riêng đểtránh nhầm
IP local/remote; không sinh cấu hình bằng solver hoặc dùng oracle. Hai dev
BGP đã chạy xong:2/2syntaxpass,1/2BFpass;BGP02 còn leakprefixH2. Giữ
defaultv1/primary.139unit+3ops tests,validator vàCLI đạt. Lab chờsudo,
chưa cófullpassv6.

[Thiết kế và kiểm chứng](phases/bgp-peer-facts-v6-20261117.md).

## Việt–Anh đã kiểm chứng — 2026-11-17

Replay8/8candidate:2pass/6fail/0environment_error;restorepass,0modelcall.
VI vàEN cùng1/4pass,4cặp một repeat. Candidate khớp hash nguồn; request khác
chỉintent. Path/regression pass đủtools; static sai next-hop,OSPF sai grammar,
BGP-VI thiếupolicy vàBGP-EN self-neighbor. Không có bất đồng BF/lab ởchecks
được đối chiếu; syntax fail không được áp lab. Giữ graderv2 cũ, không suy
ngôn ngữ tương đương từ mẫu nhỏ. Khảo sát bắt buộc đã có bằng chứng thực hiện.

[Kết quả ghép cặp](../results/language-lab-20261117/summary.json).

## Thực thi tiếp — 2026-11-17

Đã khóa8candidate Việt–Anh để replay common evaluator mới, không sinh model.
Check hash không quyền đạt; lab cần sudo Terminal. Driver có khóa, chặn drift,
dừng khi environment error vàrestorelab. Source sạch137tests+32case validator+
CLI đạt;3ops tests đạt. Bộ PDF đãxuất lại8trang/10slide với v4 hoàn tất.

[Chi tiết và lệnh Terminal](phases/dev-next-20261117.md).

## Phục hồi sau mất điện — 2026-11-17

Batch v4 đã hoàn tất trước sự cố: 72/72 lượt, 30 pass / 33 fail /
9 environment_error. Cả 9 lỗi cuối là HTTP timeout 300 giây, không phải
kết luận lỗi Batfish. B1: 9/15/0; A1: 9/12/3; A2: 12/6/6 (P/F/E).
Các snapshot tiến độ ngày 16/11 bên dưới là lịch sử.

Đã khởi động lại Ollama/Batfish bản pin và chạy tiếp chẩn đoán ở output mới.
Request bị mất điện chưa có response được giữ nguyên với token/thời gian null.
Ba request chẩn đoán hoàn tất trong khoảng 650/802/830 giây khi deadline là
900 giây: cả ba fail; hai qua syntax nhưng Batfish phát hiện thiếu prefix,
một bị chặn ở output/policy. Không thay 9 timeout gốc bằng kết quả mới.

Thử nghiệm dev BGP v5 riêng có 2/2 response, khoảng 224 giây/lượt, cả hai
syntax fail. Đây là thử đồng thời hướng dẫn grammar và biểu diễn topology,
không phải đối chứng một yếu tố hay kết quả full lab. Chưa chọn làm mặc định.
Không cần resume batch v4 đã đủ 72 lượt; bước tiếp theo là sửa có feedback
trên dev rồi kiểm chứng lab nếu candidate qua syntax/Batfish.

[Bằng chứng phục hồi](../results/dev-v4-20261117/power-recovery.json) ·
[Batch v4](../results/dev-v4-20261117/summary.json) ·
[Đối chiếu prompt](../results/dev-v4-20261117/prompt-comparison.json).

## Sửa resume interpreter — 2026-11-16 23:05 UTC+07

Nguyên nhân health resume lỗi: helper dùngsys.executable=/usr/bin/python3,
không cópybatfish, không phải kết luận Batfishhỏng. Đã sửa riêngops helper
đểpreflight/startup/health dùngvenv đãpin; không sửa source frozen.
3ops tests đạt, cótestcontroller systemPython; health thậtpass bằngvenv,
resume --manifest-only khớp.46/72summary còn nguyên, khôngtrialdở,
restorepass. Khônggenerationmới, khôngcommit/push. [Hướng dẫn](../ops/README.md).

## Dừng/resume batch đang chạy — 2026-11-16 20:44 +07

Snapshot v4 còn đang chạy: 43/72summary, {'fail': 18, 'pass': 21, 'environment_error': 4}.
Đây là tiến độ tạm, không kết quả cuối. Ước lượng còn3–5giờ từ tốc độ BGP
và static đã đo; path chưa chạy nên bất định lớn.

Đã thêmops/frozen_run_control.py ngoài source frozen: đợi trial hoàn tất,
ngắt ở health gate, kiểmrestore/results/source vàresume cùngmanifest saureboot.
Hai test tín hiệu trênprocessgiả đạt; resume --manifest-only trênrun thật đạt.
Chưa gửi tín hiệu ngắt tới batch thật. [Lệnh thao tác](../ops/README.md).

## Kết quả kiểm chứng mới nhất — 2026-11-16

Đã kiểm đủ72/72dev,208generation records;restorepass vàsourcekhớpfreeze
trước chỉnhhelper. B1=9P/15F,A1=9P/15F,A2=12P/10F/2E,trên24lượt/method.
A2 sửaStatic01 failr0→fullpassr1 cả3repeat, một ca lặp3lần; proof raw/candidate/
feedback/tool cóđủ. OSPF/eBGP vẫn yếu. DevCI A2−B1=+12.5điểm%,[0;25].

Đã phục hồiqueryBF cho76service endpoints và9nonservice: tổng85endpoint,
27pass/51fail/7error, khôngmodel/solver/labmới. Primary216VN/288structured
khôngđổi.195+33repair chưa sinh khôngnộisuy;7parsererrors giữnguyên.
B0/B1common sensitivity12ca lầnlượt36/36 và6/36pass, côngkhai nguồn/version.

Đãstart lại đúngBFcontainer vàOllamabinary đãpin saukhihealth pháthiệnstopped;
khôngpull/cài/chỉnhglobal. Reporterdevsplit/contextCLI/recoveryhealthsummary
đãsửa,130tests+validator32+CLI đạttrongsourcecopy sạch. Staging khôngđổi.
Bộreport8trang,slides,demo/bảngnghiệmthu đãcậpnhật; chưa ready-to-submit.

Đốichứngv4 đãchuẩnbị trêncùng8dev/settings,chưasinhmodel. Terminal cần sudo:
`bash scripts/run_dev_v4_control.sh`. Khôngresume launcher v1đãhoàntất sau
đổisource; giữtoànbộv1/v4,so sánh từngnhóm, chưa chạy lại24evalđãxem.

[Chi tiết](phases/dev-acceptance-and-recovery-20261116.md) ·
[Dev](../results/dev-acceptance-20261116/summary.json) ·
[Recovery85](../results/structured-saved-recovery-20261116/all-85-summary.json).

## Nghiệm thu thực thi mới nhất — 2026-11-14

- Nguồn đã nộp: Group12_Proposal.pdf,3trang; SyNET và VI–EN dev bắt buộc,
  6–8B mở rộng. [Sổ nghiệm thu](acceptance/README.md) thay phần trăm lịch sử.
- Verifierv3:12/12controls direct IPv4/traditional khớp lab,0disagreements.
  Lab restore2/2exit0;8ref/8fault tái chấm đạt.26candidate v3=6pass/20fail,
  giữ kết quả gốc6/18/2. Candidate BGP vẫn sai, không có full pass được tạo giả.
- VI–EN8/8generation đã đo, cùng request trừ intent; kết quảpartial/graderv2
  được giữ riêng. Không gọi env do thiếu lab là full pass.
-125unit/contract tests +32case validator +CLI đạt trong source copy sạch
  không có.git/runs/models/references; đã sửa2unit test lệ thuộc raw runs.
- Bổ sung regression/breakage/mốc1/3/5/cost/null và10.000case-bootstrap,
  cả3repeat được giữ trong cụm; SyNET đúng common subset12/24.
- README/troubleshooting hợp nhất; báo cáo8trang,10slides PDF vàdemo replay
  có nguồn.323local Markdown links đạt tại lần rà gần nhất. Cache tái sinh
  dọn882702bytes; raw runs,models,proposal,benchmark vàsymlink giữ nguyên.
-1845hashVN không đổi,structured288/results hash khớp gốc; index staged
  giữ nguyên. Chưa commit/push. [Hồ sơ](../results/acceptance-20261114/).
- Đã prepare/check72dev trajectories bằngrun_dev_acceptance.py (8ca×3method×3repeat,
  cùngv1/context12288/output3072). Cần sudo Terminal; chưa có generation/kết quả
  của batch này tại lúc khóa. Chưa tự sửa thành fullpass, chưa recovery đầy đủ
  76structured, chưa fresh-host lab/video-demo; chưa sẵn sàng nộp.

> Cập nhật nguồn nghiệm thu 2026-11-14: đã đọc đủ3trang `Group12_Proposal.pdf` đã nộp. Bốn nhánh gồm SyNET; Việt–Anh dev bắt buộc;6–8B mở rộng. Phần chọn DOCX/ước lượng67% bên dưới là lịch sử, đã được [bảng nghiệm thu](acceptance/README.md) thay thế. Không thay provenance số liệu gốc.

# Trạng thái kỹ thuật — 2026-11-11

## Audit mức hoàn thành và kế hoạch nghiệm thu — 2026-11-14

- Đã đọc PDF đề gốc và đúng ` Group12_Proposal_SyNET_Baseline.docx.docx`
  người dùng chỉ định. Nội dung3Qwen, không SyNET; bản đuôi đơn trước đó là
  4nhánh/2mode. Giữ cả provenance và sổ cam kết trước, không tự bỏ B0 hoặc
  ghi đè nguồn gốc/campaign cũ.
- Ước lượng67/100khối lượng/readiness theo10nhóm có trọng số (khoảng65–70%),
  không là điểm môn hoặc success rate. Đã có benchmark32ca, tools/labs thật,
  loops/logs và216Vietnamese/288structured records; self-repair full pass,
  BGP/verifier, surveyVI–EN/6–8B và bộ sản phẩm nộp còn thiếu/partial.
- Model inventory đọc15:56:27UTC+07chỉ cóQwen4B. Chưa thấy evidence khảo sát
  6–8B hoặc VI–EN intent pairs; không dùng structured để thay English survey.
  Chưa thấy report6–10trang/slides/video-demo hoàn chỉnh trong phạm vi kiểm kê.
- Kế hoạch có dependency và tiêu chí done: khóa sổ nguồn→calibration BGP→
  survey/dev full trajectories→freeze/evaluation minh bạch→metric/report/demo/
  packaging. Không timebox theo ngày/buổi, không hứa điểm hoặc100%intent pass.
- [Báo cáo tiến độ/kế hoạch](phases/project-status-and-completion-plan-20261114.md),
  [bảng trạng thái](../results/project-status-20261114.json).
  Audit chỉ đọc và ghi tài liệu, không chạy model/lab mới hoặc thay raw results.

## Chốt replay đủ26candidate — 2026-11-14

- Continuation03 đã kiểm đúng BGP02/context12288/round-1 còn thiếu. Tổng kết
  replay02+03:26identity duy nhất,6pass/18fail/2environment_error,0pending;
  giữ25verdict cũ, không retry và không model generation trong replay.
- Reference8/8 và fault8/8 đạt theo evidence02. BGP01 labfail/Batfishpass với
  17property bất đồng. BGP02 hai report cùngfail nhưng5property bất đồng;
  snapshot10Established/4Active,14Policy/0prefix nhận. Giữ error ở cả hai.
- Restore03 hai bước exit0; summary cuối pass lúc15:06:51.558410 UTC+07.
  Integrity code/protected/parent inputs đều unchanged; không suy hiện trạng
  máy sau thời điểm ghi nhận. Script03 blocked/exit2 là kết quả conservative
  vì bất đồng, không phải còn candidate chưa chạy. Scope replay đã kết thúc.
- [Báo cáo](phases/dev-remediation-20261114.md),
  [summary26](../results/dev-remediation-20261114/full-replay-summary.json),
  [CSV26](../results/dev-remediation-20261114/full-replay-candidates.csv).
  112unit/contract tests của code giữ nguyên; không có thay đổi grader mới.
- OSPF v4 có full lab pass; chưa có cải thiện tổng thể (pilot v1/v4 cap2048
  cùng3/8ca cuối đạt, static/path có regression). Không đổi default hoặc
  kết quả216eval. Bước nghiên cứu tiếp: calibration policy/peering Batfish–FRR
  và prompt theo giao thức trên dev; chưa chạy campaign/model mới.

## Root replay02 và phần còn lại — 2026-11-14

- Reference8/8 pass, fault8/8 phát hiện đúng bằng lab+Batfish thật. Đã replay
  25/26candidate:6pass/18fail/1environment_error; không là25ca độc lập.
  Các candidate OSPF01/02 v4 đã có full lab evidence. V1/v4 cap2048 đều3/8ca
  cuối pass trong pilot, nên chưa có cải thiện tổng thể.
- BGP01/context12288 labfail/Batfishpass,17property_id bất đồng;14peers
  Established nhưng cả14Policy/0prefix nhận, candidate thiếu import/export
  policy. Giữenvironment_error; không gọi Batfish-only pass là full pass.
- Restore02 hai bước exit0; triangle reset evidence14:49:42.112unit/contract
  tests trước đó giữ nguyên; không sửa grader cho phù hợp candidate.
- Đã khóa continuation đúng1candidate BGP02/context12288/round-1 chưa chạy,
  giữ25verdict kể cảerror, không retry/model generation. Dùng cùng source/code
  và8reference/8fault có hash, fresh API readiness và clean lab reset khi chạy.
  Launcher hiện hành: `bash runs/dev-remediation-20261114-01/run-lab-in-terminal-03.sh`.
  Guard plan bị đổi sang retryBGP01 đã kiểm offline và từ chối trước thực thi.
- [Báo cáo](phases/dev-remediation-20261114.md),
  [audit02](../results/dev-remediation-20261114/replay-02-audit.json),
  [CSV25candidate](../results/dev-remediation-20261114/replay-02-candidates.csv).
  Chưa có kết quả candidate cuối; sudo trong phiên công cụ cần mật khẩu.

## Root replay01: sửa readiness driver — 2026-11-14

- Lượt người dùng chạy trả exit2, blocked tại fault static01; candidate được
  đánh giá0/26. Reference static01 pass; fault thật fail đúng ở lab/Batfish.
  Driver đã so property native `intent.reachability` thay vì property_id chuẩn.
- Đã sửa matching canonical flow ID, vẫn bắt đúng flow/device/status/evidence
  ở cả hai tool. Grader FRR/Batfish/lab và dữ liệu model không đổi. Terminal
  nay in kết quả controls, final status/error/counts và summary path.
- 112 unit/contract tests đạt; fixture từ output thật và test orchestration
  mocked bảo đảm không chặn nhầm fault đã được phát hiện. Audit offline riêng
  không đổi nhãn raw01. Restore01 hai bước exit0, triangle reset14:13:47.
- Freeze mới replay-source-02 giữ source hashes cũ, chỉ đổi hash driver theo
  delta có parent. Launcher hiện hành:
  `bash runs/dev-remediation-20261114-01/run-lab-in-terminal-02.sh`.
  Output/log/exit mới02, không model generation hoặc overwrite01. Cần mật khẩu
  sudo Terminal; chưa có verdict lab cho26candidate.
- [Báo cáo](phases/dev-remediation-20261114.md),
  [audit riêng](../results/dev-remediation-20261114/replay-01-audit.json).

## Rà soát và xử lý trên dev — 2026-11-14

- Đã bổ sung location/category cho output errors, diagnostics command/self-peer
  từ FRR thật, và shared isolation diff. `area` được phép qua execution gate sau
  probe grammar; FRR vẫn từ chối bare area. Không rewrite/salvage output LLM.
- Guard tiếp tục chặn metric/linkdown/route host thay đổi, chỉ không coi thứ tự
  liệt kê route là thay đổi. Replay offline cả ba snapshot error cũ vẫn chặn.
- 108 unit/contract tests đạt; 11/11 assertion grammar FRR đạt; explicit-policy
  probe Batfish có0 initIssues/parseWarning; 8/8 reference dev syntax/Batfish đạt.
  Đây chưa phải lab readiness mới.
- V3 giữ riêng ở16call/10nhánh rồi dừng coverage: FRR chấp nhận
  `no bgp ebgp-requires-policy`, parser Batfish pin không nhận. Không bỏ warning.
- V4 dùng policy import/export tường minh. Pilot đầy đủ16nhánh/26calls,
  v1/v4 cùngcap2048/context8192: full syntax cuối4/8→6/8 nhưng Batfish3/8→3/8;
  cải thiện OSPF đi kèm regression static/path. Bốn output BGP v4 bị cắt cap2048.
- Follow-up riêng đúng hai BGP dev với cap3072, cùng v1/v4, giữ context8192;
  không thay output2048 hoặc kết quả216eval. Root replay sẽ giữ mọi candidate
  của từng đợt, không best-of, trước đó chạy reference/fault controls đủ tool.
- Follow-up3072 đã dừng sau3call vì lần sửa cần8333token vượt context8192;
  giữ nguyên nhánh dở và output đầy đủ2799token. Context12288 diagnostic riêng
  đã chạy đủ3call: BGP01 một A2 repair qua FRR/Batfish; BGP02 sau một sửa qua
  full syntax nhưng Batfish fail semantic prefix policy. Actual context12288
  đã được API xác nhận, không length stop ở đợt này.
- Tổng48call dev mới, đủ raw/metrics. Audit replay-source đã khóa20nhánh có
  record/26candidate từ v4 và các follow-up; giữ cả candidate lỗi/đầu/cuối và
  nhánh dở, không best-of. Hash1.845artifact nguồn eval cũ còn nguyên.
  Sudo lúc14:07:14 vẫn cần mật khẩu; chạy
  `bash runs/dev-remediation-20261114-01/run-lab-in-terminal.sh` để replay,
  không gọi model lại. Chưa có intent pass mới đủ lab evidence.
- [Báo cáo chi tiết](phases/dev-remediation-20261114.md),
  [thống kê](../results/dev-remediation-20261114/summary.json),
  [CSV](../results/dev-remediation-20261114/trials.csv).
  Chưa chọn prompt mới làm default, chưa có intent pass mới khi thiếu lab/root.
  Không cài dependency/model, đổi route host, commit/push hoặc Git index.

## Cập nhật kết quả Vietnamese — 2026-11-14

- Đã xác nhận campaign continuation đủ 216/216 identity và summary cuối:
  35 pass, 178 fail, 3 environment_error; restore static base sạch pass lúc
  07:14:27 UTC+07 theo evidence đã lưu.
- B1 11/72 pass, A1 12/72, A2 12/72. Không fail→pass trong vòng sửa; 811 lần
  sinh không bị cắt do output cap, context thực 8192 và preflight đạt toàn bộ.
- Tầng chặn cuối: 76 fail syntax/load FRR, 24 fail execution policy, 78 fail
  định tuyến/đường đi. Ba error có biến động route Wi-Fi host trong reset;
  không tự đổi nhãn hoặc quy trách nhiệm cho model/runner.
- [Báo cáo nguyên nhân và hướng khắc phục](phases/official-vietnamese-evaluation-20261114.md),
  [CSV](../results/official-vietnamese-20261114/trials.csv),
  [thống kê và CI](../results/official-vietnamese-20261114/summary.json).
  Script offline `scripts/report_vietnamese_completed.py` kiểm identity/summary,
  terminal tool evidence và restore, bootstrap 10.000 mẫu theo ca trong nhóm.
- Đã phân tích artifact lab thật, không chạy model/lab mới; chưa thay prompt,
  settings/oracle/evaluator, không commit/push. Bước tiếp theo là audit grammar,
  peer/next-hop mapping, feedback và reset guard trên dev có đối chứng. Giữ kết
  quả eval đã freeze; không tinh chỉnh theo eval rồi tuyên bố kiểm định độc lập.
- Các phần dưới là lịch sử các giai đoạn; trạng thái Vietnamese chờ/BLOCKED
  trước recovery không thay kết quả hoàn tất vừa ghi nhận. Structured/B0 giữ
  báo cáo riêng.

## Đã triển khai và kiểm chứng

- Đã đối chiếu proposal SyNET đúng với các bản cũ; nguồn/hash tại
  [proposal-source](../results/proposal-source.json). Giữ nguyên thay đổi có sẵn,
  không commit/push/reset/clean.
- SyNET pin commit, Python 2/Z3 và dependency/hash trong container riêng, có patch
  compatibility/export/seed tái lập. Ví dụ static tác giả xuất đủ 8 tuple khớp
  8 yêu cầu sau patch; ví dụ BGP gốc timeout. B0 legacy static và path/regression
  đạt syntax + Batfish + lab; adapter OSPF/BGP chưa hỗ trợ. Không thay SyNET bằng template.
- Batfish pin image digest/PyBatfish, snapshot kiểm địa chỉ/link/host, parse/initIssues,
  routes/reachability/traces/OSPF/prefix. Cảnh báo chưa nhận diện chặn pass.
  Calibration thật gồm reference và lỗi syntax/return-route/path/regression/ECMP.
- Benchmark 32 ca, mỗi nhóm 2 dev + 6 evaluation; public spec tách oracle/reference
  và cost thiết kế. Hai input mode riêng. Reference độc lập output LLM;
  validator kiểm cân bằng, adjacency, tương đương và trùng kịch bản.
- v2-02: **8/8 dev reference đạt syntax + Batfish + lab**, gồm sáu router/sáu AS,
  eBGP và prefix policy. Đây là bằng chứng reference, không phải model success.
  Fault controls phát hiện bất đồng do ping phụ thuộc chiều về; workflow chặn
  Qwen và restore thành công, giữ nguyên log.
- 55 unit/contract tests đạt. Audit integration đã đọc artifact thật:
  4 kiểm Batfish và 4 kiểm trajectory legacy đạt. Skip vì thiếu dependency/evidence
  không được tính là integration pass.

## Pilot và phần đang kiểm chứng

- Pilot structured legacy: 12 trial/36 generation; B0 static/path pass, OSPF
  unsupported; B1/A1 cả ba ca fail; A2 OSPF/path fail, static environment_error.
  Có 12 generation bị cắt input: chỉ giữ diagnostic, không dùng làm kết quả v2.
  Chi tiết [legacy summary](../results/legacy-structured-pilot.json).
- Đã sửa parser BGP/readiness bằng fixture thật và phân loại candidate sai IP/
  default route thành violation. Không sửa oracle để làm pass.
- Bộ đo chiều đi mới bắt gói ICMP tại router/đích, dùng TTL và adjacency để dựng
  đường quan sát; ping/traceroute giữ làm diagnostic. Không suy all_paths từ
  hữu hạn probe. v2-03 đã kiểm thật: 8/8 reference pass và 8/8 lỗi gieo bị phát hiện đúng đích,
  không còn bất đồng Batfish/lab trong 16 lượt kiểm này.
- A1/A2 độc lập, cùng initial input/settings, tối đa 6 generation; A1 chỉ PASS/FAIL,
  A2 lỗi có cấu trúc. Policy v2 giữ initial + latest, đếm tokenizer local theo
  template/hash, reserve output/context, so API token và context thực.
  Hai pilot v2-03 đã hoàn tất; kết quả lịch sử giữ nguyên, replay grader lưu riêng.
- Runner lưu manifest/raw/candidate/per-property/evidence/timing; resume không ghi đè,
  không retry chọn kết quả. Bootstrap ghép cặp theo ca trong nhóm. Đã chuẩn bị
  lệnh evaluation, **chưa gọi LLM trên 24 evaluation**.

## Trạng thái thực thi và giới hạn

`runs/dev-acceptance-v2-03` đã hoàn tất cả structured (32 trial) và Vietnamese
(24 trial), parent là v2-02. Structured: 4 pass, 22 fail, 4 unsupported, 2 environment_error;
Vietnamese: 9 pass, 11 fail, 4 environment_error. Đây là repeat 0 duy nhất, chưa phải
thiết kế ba lượt. Reference/fault controls đạt và workflow đã restore lab. Kết quả
lịch sử, oracle, prompt và model được giữ nguyên; không resume pilot.
v2-01 và v2-02 bị chặn trước generation; mọi thất bại/bất đồng được giữ local.

Coverage SyNET OSPF-only/BGP/renderer còn mở; không suy unsat mô hình thành mạng
thực vô nghiệm. ECMP/all_paths thiếu chứng cứ lab vẫn không chấm được. Việc đổi
baseline cần quyết định phương pháp riêng, chưa thực hiện. Chỉ chạy đánh giá
chính thức sau khi rà lại readiness/design; không dùng evaluation chỉnh prompt.

Prompt giao việc giữ local ở docs/prompts/, ignore đúng đường dẫn, bốn file đã
bỏ index bằng git rm --cached. Prompt thực nghiệm ở prompts/ giữ trong Git;
index có thay đổi staged, chưa commit. Log lớn giữ local, không xóa.

Runbook: [SyNET](reproducibility/synet.md), [Batfish](reproducibility/batfish.md),
[experiments](reproducibility/experiments.md), [sixrouter](../labs/sixrouter/README.md).


## Audit environment_error v2-03 — 2026-11-11

- Đối chiếu results/summary/record: 6 trial = 6 vòng lỗi; inventory và stdout/stderr
  tại `runs/dev-env-audit-v2-03-20261111/audit.json`. Báo cáo chi tiết:
  [audit và replay](phases/dev-env-audit-v2-03.md).
- BGP structured A1/A2: cấu hình đã nạp; tắt default IPv4 activation và thiếu
  neighbor activate. FRR trả `{}` ở cả IPv4/all summary. Parser mới chỉ xác nhận
  trường hợp này khi có running-config/daemon/all-AF corroboration; các `{}` khác
  giữ environment_error. Replay query/parser cô lập xác nhận thiếu peer IPv4.
- OSPF Vietnamese A2 round 1: `router ospf 1` bị FRR default-instance từ chối;
  sửa nhầm phân loại từ substring `is not running`. Replay giữ mode lab, fail exit 2.
  Public schema chưa mô tả rõ instance mode; không đổi schema/prompt để sửa hồi tố.
- Ba reset Vietnamese: cleanup/deploy không lỗi; load R1 exit 13 do self-neighbor
  `10.6.6.2`. Syntax gate thiếu kernel interface/address nên trước đây bỏ lọt.
  Replay có địa chỉ nền bắt fail trước deploy. Evaluator lưu stdout/stderr lifecycle
  vào thư mục evidence riêng để tránh chỉ còn CalledProcessError.
- Lưu before, after và after-addresses riêng, không chỉnh candidate. Ba reference
  OSPF/BGP và ba fault candidate đều qua syntax/load mới (fault semantic không bị
  biến thành syntax fail). 56 unit/contract và 6 historical-artifact audit tests đạt.
- **Chưa xác minh mới** reset/reference đối chứng/hội tụ/đường đi và phát hiện fault
  semantic trên lab thật sau sửa: `sudo -n` yêu cầu mật khẩu. Chỉ thao tác Docker
  syntax container cô lập, đã dọn; lab nền không bị thay đổi. Artifact cũ 8/8 reference
  + 8/8 targeted fault vẫn đạt audit nhưng không thay thế integration sau sửa.
- Chưa đủ căn cứ đóng bước audit để phân tích định lượng chất lượng Qwen dev:
  cần replay lifecycle/reference và fault checks thật; các trajectory dừng sớm không
  được suy thành kết quả agent đầy đủ sau khi đổi grader. Không gọi Qwen/evaluation.

### Chuẩn bị integration replay tiếp nối (trạng thái trước lượt chạy thật)

- Thêm `scripts/replay_dev_env_audit.py`: runner chỉ replay dev candidate/control
  qua evaluator hiện có, plan/hash, khóa lab, assert thuộc tính và restore trong
  finally. Không gọi model/resume/evaluation. Dùng interpreter Batfish hiện có.
- Preflight mới: `runs/dev-env-audit-v2-03-integration-preflight-20261111-01/`;
  log unit ở `runs/dev-env-audit-v2-03-integration-checks-20261111-01/` (61 tests đạt).
  Sáu candidate được kiểm hash theo audit và bản evaluator gốc; candidate giữ nguyên.
- Batfish đã khởi động lại đúng container pin, endpoint version hoạt động. Sudo
  vẫn yêu cầu mật khẩu; integration và bảng kết quả thật đang chờ người dùng
  chạy trong Terminal. Chưa đóng audit hoặc suy thành kết quả chất lượng Qwen.


### Integration audit v2-03 đã kiểm chứng — 2026-11-11

- Run thật: `runs/dev-env-audit-v2-03-integration-live-20261111-01/`.
  14/14 assertion đạt: sáu candidate fail đúng nguyên nhân, năm reference pass,
  ba fault semantic bị bắt đúng thuộc tính ở cả lab và Batfish; không bất đồng.
- Hai structured BGP thiếu IPv4 activation trên 6/6 router; có running-config,
  daemon và hai summary corroboration. OSPF instance (exit 2) và ba self-neighbor
  (exit 13) bị chặn tại daemon_load, không deploy candidate vào lab.
- Hai reset sixrouter độc lập đạt, đủ chín container và ID thay mới; reference
  đối chứng đạt. Destroy sixrouter + reset triangle3 static base đạt, tài nguyên
  khác/network/route host giữ nguyên. Đủ evidence lifecycle và intent riêng.
- Summary raw giữ `blocked` vì fingerprint tính nhầm hai metadata runtime
  `clab-*/topology-data.json` là source. Đối chiếu manifest xác minh chỉ hai file
  này đổi, source thực/input/oracle/prompt/Git index không đổi. Sửa fingerprint,
  thêm regression test; 62 unit/contract tests đạt, diff check đạt. Không chạy lại
  lab sau thay đổi chỉ fingerprint, không sửa kết quả thật.
- Review/verdict riêng: `runs/dev-env-audit-v2-03-integration-review-20261111-01/`.
  **Đóng audit sáu environment_error theo review.** Các ghi chú thiếu sudo/chưa
  integration ở phần trên là lịch sử trước run này. Có thể phân tích Qwen dev
  lịch sử với caveat grader/trajectory dừng sớm; không bịa các vòng repair thiếu,
  không đổi kết quả v2-03, không gọi model/evaluation/commit/push.


## Bước 2 — phân tích Qwen dev v2-03, 2026-11-11

- Đã phân tích offline 48 trial B1/A1/A2, 153 vòng, đủ payload request và raw
  response gốc; bảng từng trial, lỗi đầu/cuối/calls/stop và sáu trajectory dừng
  sớm ở [phân tích Qwen](phases/dev-qwen-failure-analysis-v2-03.md). Chi tiết dẫn
  xuất local: `runs/dev-qwen-analysis-v2-03-20261111/analysis.json`.
- 12 output bị cắt đúng cap 2048, đều thuộc structured BGP02 A1/A2; 153/153
  context preflight hợp lệ, API input tokens khớp và context thực 8192. Không có
  bằng chứng mất input. 34 vòng lỗi đầu FRR syntax, 27 vòng execution policy;
  các nhóm round tương quan, không là mẫu lỗi độc lập.
- Static thường chọn next hop sai; 17/20 trajectory hết budget lặp output
  r1–r5, không có fail→pass. 57 feedback A1 đúng FAIL; 48 A2 khớp đầy đủ lỗi
  vòng trước, không bị giảm số lỗi/cắt observation. Feedback semantic chưa luôn
  chỉ rõ router/next hop gây lỗi.
- Tám cặp input cùng topology/base và truyền đủ yêu cầu công khai; structured
  JSON và intent Vietnamese khác biểu diễn. Vietnamese pass 9/24, structured
  0/24; một repeat và 4/16 bộ output đầu khác nhau dù cùng request/seed ngăn
  quy kết chênh lệch cho ngôn ngữ. Không thay trạng thái lịch sử bằng replay.
- Đề xuất duy nhất: diagnostic output budget 2048 vs 3072, prompt cũ/evaluator
  mới, A1 structured trên dev_ebgp_prefix_01 và dev_ebgp_prefix_02, một repeat,
  4 trajectory tối đa 24 generation. Primary là giảm CUT, không mặc định intent
  pass. Lệnh đã đối chiếu CLI ở báo cáo; CLI không có --settings/--num-predict,
  cần chuẩn bị settings ở bước được phép sau. **Chưa thay prompt/config hoặc
  thực thi thí nghiệm**, không gọi Qwen/lab/evaluation/commit/push. B0 và coverage
  ECMP/all_paths giữ thành giới hạn riêng.

## Thí nghiệm output budget — chuẩn bị thực thi

- Đã thêm `--output-budget` vào run_benchmark, override theo run bằng settings
  copy; default giữ 2048, không sửa config chung. Manifest giữ schema 2, budget
  hiệu lực ở settings.options.num_predict và reserve metadata. Test default,
  override, manifest/resume scratch và payload initial/repair đạt; tổng 66 tests.
- Preflight `runs/dev-qwen-output-budget-preparation-20261111-01/`: khóa lab khả
  dụng, không thấy runner khác, Batfish hoạt động. Ollama đã start lại bằng
  launcher local pin sau connection refused; metadata/digest/template đạt.
- Với payload A1 đã lưu của hai ca, input tối đa 3855 token; reserve 3072 và
  margin 64 vẫn dư ít nhất 1201 trong context 8192. Payload sửa mới sẽ được đo
  thật trước từng call; không tăng context nếu xung đột.
- Chưa có generation mới: sudo yêu cầu mật khẩu. Đã chuẩn bị script Terminal
  chạy tuần tự output 2048/3072, đúng hai ca dev, cùng evidence, kiểm restore và
  payload sau mỗi nhánh. [Kế hoạch và trạng thái](phases/dev-qwen-output-budget-pilot.md).
  Chờ artifact thật để so sánh; chưa đủ dữ liệu chọn budget. Không đổi prompt,
  oracle/model hoặc Git index; không chạy evaluation/commit/push.


## Output-budget dev pilot đã chạy — 2026-11-11

- Đã đọc đủ hai output 2048/3072, bốn trajectory A1/structured, đúng hai ca
  dev_ebgp_prefix_01/dev_ebgp_prefix_02, mỗi trajectory sáu generation; tổng 24.
  [Bảng kết quả và so vòng](phases/dev-qwen-output-budget-pilot.md).
- Cả hai budget **0/12 output length**; cả 24 JSON parse được nhưng FRR
  vtysh_parser fail, không tới daemon load/Batfish/lab intent. Cả bốn fail do
  repair_budget_exhausted. Control mới không tái hiện CUT lịch sử, nên chưa
  chứng minh tăng budget giảm CUT. Không thay bằng kết quả v2-03 để so causal.
- BGP02/3072 sinh 2051–2052 token/output, đóng JSON nhưng thêm biến thể command
  ebgp-restart không hợp lệ; output tăng 5,7%, trial wall tăng 7,6%, vẫn syntax fail.
  BGP01/3072 output giảm 27,9%, wall giảm 38,8% nhưng vẫn syntax fail; không quy
  hiệu ứng thời gian cho cap từ một repeat/nội dung response khác.
- Manifest hai nhánh chỉ khác cap/reserve; kiểm 24 payload và context/digest đạt,
  context 8192 giữ nguyên, treatment headroom tối thiểu 1199 token. Hai restore
  đều Session pass về triangle3 static base; không có lỗi hạ tầng mới. Artifact,
  prompt/config/oracle và Git index giữ nguyên; diff check đạt.
- Review riêng `runs/dev-qwen-output-budget-review-20261111-01/comparison.json`.
  **Chưa đủ dữ liệu chọn cap tốt hơn; tạm giữ default 2048**, không nâng mặc định
  lên 3072. Nút thắt quan sát được hiện tại là cú pháp FRR; kết luận thăm dò,
  B0/ECMP coverage và evaluation vẫn ngoài phạm vi. Các ghi chú chờ Terminal
  ở phần chuẩn bị trước đó là lịch sử, đã được lượt chạy này giải quyết.


## Thí nghiệm hướng dẫn cú pháp FRR — đã chuẩn bị

- Đã đọc command bị từ chối từ hai artifact budget 2048/3072 và xác minh chín
  probe trung tính trên FRR image pin: bốn positive parser/load và năm negative
  đúng kỳ vọng; không reset lab/candidate dev trong bước xác minh này.
- Thêm prompt riêng `frr-system-v2-ebgp-syntax.txt`: chỉ nối khối cú pháp chung
  vào v1, không chứa IP/ASN/lời giải ca. Giữ byte-exact v1 và prompt manifest cũ.
  `--prompt-version` override theo run, default v1; manifest ghi selected prompt
  cùng version/hash của cả hai. Không sửa execution policy/evaluator/oracle/model.
- 70 tests đạt; initial/repair chỉ đổi system prompt, A1 vẫn literal FAIL. Context
  local của payload v2 đã lưu tối đa 3923 token, reserve 2048 + margin còn dư ít
  nhất 2157 trong 8192. Services/model/template/lock sẵn sàng; sudo cần mật khẩu.
- Chưa sinh Qwen mới. Đã chuẩn bị Terminal script cho control mới/treatment mới,
  A1 structured, đúng hai ca BGP, repeat 1, cap 2048, tổng tối đa 24 generation,
  kiểm prompt/payload/restore sau từng nhánh. Output:
  `runs/dev-qwen-frr-syntax-control-01` và `runs/dev-qwen-frr-syntax-treatment-01`.
  [Báo cáo và kế hoạch](phases/dev-qwen-frr-syntax-pilot.md); chờ artifact thật
  để kết luận giữ hướng dẫn hay điều tra lỗi còn lại. Không evaluation/commit/push.


## FRR-syntax prompt pilot đã chạy — 2026-11-11

- Hai output control-v1/treatment-v2 đã hoàn tất đúng bốn trajectory, 24 lần sinh;
  prompt/hash thực trong mọi initial/repair đúng manifest. Các thiết lập còn lại,
  evaluator/input/evidence khớp; cap 2048/context 8192 không đổi, không context
  block hoặc output length. Cả hai Session restore đạt về triangle3 static base.
- Full syntax **0/6 ở cả bốn trajectory**, không candidate nào tới Batfish/lab
  intent; cả bốn fail do repair_budget_exhausted. BGP02/v2 riêng dry parser qua
  5/6 vòng từ r1, nhưng daemon_load fail self-neighbor trên R1/R2/R4/R5/R6. Không
  gọi 5/6 parser này là syntax pass; self-neighbor đã có r0, chỉ bị che bởi parser.
- BGP01/v2 vẫn lặp no bgp ebgp-requires-ibgp và sinh thêm no bgp
  ebgp-requires-external/restart, no ebgp-multipath. Các dạng neighbor sai cũ
  biến mất nhưng chuyển thành lỗi phủ định không hợp lệ. Cả bốn trajectory lặp
  nguyên output r1–r5. Chi phí thấp hơn ở lượt này không chứng minh prompt tốt
  hơn về định tuyến; không có fail→pass.
- [Báo cáo thực tế](phases/dev-qwen-frr-syntax-pilot.md), review dẫn xuất riêng:
  `runs/dev-qwen-frr-syntax-review-20261111-01/comparison.json`. Chưa nên giữ
  nguyên v2 làm prompt ưu tiên: cần điều tra cách diễn đạt phủ định và mapping
  peer/local IP; giữ v2 làm đối chứng, không tự đổi prompt hoặc chạy thêm.
  Một repeat mỗi ca chỉ cho nhận định thăm dò. Không sửa raw run/policy/oracle/
  Git index, không rerun/evaluation/commit/push; diff check đạt.


## Pilot diagnostic một vòng sửa cùng candidate — đã chuẩn bị

- Chọn trước treatment/v2 BGP01 r0 (FRR command sai) và BGP02 r1 (parser pass,
  daemon load self-neighbor); xác minh record/config/hash, không đổi artifact.
  [Nguồn và payload](phases/dev-single-repair-feedback-pilot.md). Full per-file
  hash/bundle tại `runs/dev-one-repair-feedback-preparation-20261111-01/`.
- Mỗi source tạo hai payload bằng repair_messages hiện có: A1 literal FAIL,
  A2 gửi nguyên chi tiết record. BGP01 6/6 lỗi parser, BGP02 5/5 daemon errors,
  không cắt observation hay bỏ lỗi vì context. Có router, self-neighbor message
  và IP neighbor lỗi từ stdout/stderr; không thêm IP peer đúng/solution/oracle.
  Từng cặp chỉ khác feedback; prompt v2/input/candidate/options giữ nguyên.
- Entry point `scripts/saved_candidate_repair.py` và optional generation_limit
  của trajectory bảo đảm đúng một call/nhánh, tối đa 4. Benchmark default giữ
  sáu call; 76 tests đạt. Đây không phải A1/A2 benchmark đầy đủ và không resume.
- Preflight model/template/Batfish/lock đạt, payload input lớn nhất 5382 token,
  context 8192/output 2048/margin 64 còn dư 698. Chưa có generation mới vì sudo
  cần mật khẩu. Đã chuẩn bị plan và lệnh Terminal; output dự kiến
  `runs/dev-one-repair-feedback-01/summary.json` + results từng nhánh; sau chạy
  mới cập nhật bảng kết quả. Prompt/policy/oracle/model/Git index giữ nguyên;
  không evaluation/commit/push.


## Pilot một vòng sửa cùng candidate đã hoàn tất — 2026-11-11

- Run `runs/dev-one-repair-feedback-01`: completed, đúng 4 generation, một call
  mỗi source × A1/A2; không phải benchmark chính thức. Payload thực khớp plan,
  từng cặp chỉ khác feedback. A2 giữ đủ 6 parser errors / 5 daemon errors, không
  crop/drop; source/prompt/model/options/context giữ nguyên, không length output.
- A1 giữ nguyên cả hai candidate. A2/BGP01 xóa command sai, parser 6/6 pass nhưng
  daemon load fail self-neighbor vốn có trên năm router; A2/BGP02 xóa vài neighbor
  khác nhưng giữ nguyên cả sáu self-neighbor bị báo, còn xóa hai neighbor của
  link trực tiếp. Cả bốn full syntax fail, không tới Batfish/lab intent.
- Tổng engine (s), input/output token: BGP01 A1 148,31 (3510/1545), A2 145,71
  (4917/1245); BGP02 A1 162,04 (3644/1677), A2 217,45 (5382/1620). Không suy chi
  phí/success tổng quát từ một sample/method. Hai restore step/Session pass,
  integrity code/protected/resources khác giữ nguyên.
- [Báo cáo kết quả và artifact](phases/dev-single-repair-feedback-pilot.md),
  review `runs/dev-one-repair-feedback-review-20261111-01/comparison.json`.
  Tín hiệu A2 chỉ rõ ở parser BGP01; lỗi self-neighbor chưa được giải quyết dù
  feedback đủ chi tiết. Tiếp theo nên điều tra mapping local/peer và việc model
  áp dụng feedback; không mặc định builder mất thông tin. Chưa viết feedback
  tay/prompt mới hoặc gọi thêm model; bốn call được phép đã dùng hết. Không thay
  benchmark, không evaluation/commit/push; raw/policy/oracle/Git index giữ nguyên.


## Pilot biểu diễn topology BGP02/A2 — đã chuẩn bị 2026-11-11

- Actual payload trước có đủ IP hai đầu nhưng phải nối links với node/interface
  inventory. Sáu self-neighbor vẫn còn sau A2; ba neighbor remote-as bị xóa,
  trong đó hai trỏ tới đầu link trực tiếp. Không suy nguyên nhân hay peer intent
  từ diff; source record mới xác nhận syntax/daemon, chưa tới intent.
- [Thiết kế và bằng chứng](phases/dev-topology-representation-pilot.md): cùng
  source BGP02/v2 r1, A2 feedback nguyên bản, chỉ đổi topology sang dòng vật lý
  local/remote theo router. Bao phủ host links, không oracle/neighbor solution.
- Entry point topology_repair_pilot dùng chung one-call trajectory/evaluator,
  tối đa hai call; plan tại runs/dev-topology-view-plan-20261111-01/plan.json.
  Context 8192/cap2048 giữ nguyên: input 5382/6031, dư 698/49 token sau margin.
- 79 tests đạt; runner/model/Batfish/image pin preflight đạt. Sudo cần mật khẩu,
  chưa có generation hoặc integration mới. Chờ Terminal chạy output mới
  runs/dev-topology-view-repair-01 rồi mới báo self-neighbor/intent/restore thật.
  Raw cũ/prompt/oracle/policy/index giữ nguyên; không evaluation/commit/push.


## Pilot topology BGP02/A2 đã hoàn tất — 2026-11-11

- Run dev-topology-view-repair-01 completed, đúng hai call, payload khớp plan;
  chỉ topology khác, prompt/source/feedback/model/options giữ nguyên. Không length,
  input token thực 5382/6031, context 8192/output 2048 không đổi.
- Cả hai self-neighbor 6→6, parser 6/6, daemon load 1/6; R1/R2/R4/R5/R6 exit13,
  R3 pass. Thao tác lỗi đầu: R1 isolated daemon load, local neighbor 10.6.6.2.
  Không tới required-peer/Batfish/lab intent; cả hai candidate fail, không env lỗi.
- Control xóa ba neighbor và trùng output A2 trước; treatment xóa năm neighbor
  không trực tiếp, giữ hai direct-link neighbor control đã xóa, nhưng không sửa
  lỗi mục tiêu. Token in/out 5382/1620 vs 6031/1552; tổng engine 213,29/234,06 s.
- Six-destroy + triangle-reset exit0; deep lifecycle summary pass và direct-link
  smoke 12/12, xác nhận restore theo scope, không xác nhận intent. Protected/code/
  index/nguồn cũ/resources khác không đổi. Review riêng tại
  runs/dev-topology-view-review-20261111-01/comparison.json.
- [Báo cáo thực tế](phases/dev-topology-representation-pilot.md): chưa chọn cách
  biểu diễn mới làm mặc định, chưa thấy giảm self-neighbor; chỉ kết luận thăm dò
  một nguồn/một lần sửa. Cần điều tra model áp dụng feedback/neo candidate;
  không tự chạy thêm. Chỉ sửa docs/README và lưu review; diff check đạt,
  không gọi model/lab lại, không evaluation/commit/push.


## Chuẩn bị đánh giá chính thức — BLOCKED, 2026-11-11

- [Hồ sơ readiness và lệnh](phases/evaluation-readiness.md): đề xuất v1 chung
  B1/A1/A2, topology cũ, output2048/context8192, seed539 và sampling giữ nguyên.
  V2 chỉ từng cải thiện parser BGP02, chưa qua daemon load; không chọn làm default.
- Đã kiểm 32 input/schema/contracts, 24 eval đúng6/nhóm và không trùng scenario
  dev; dựng/lưu48 public payload và count context offline, max2086 token. B0
  static/path-regression có tập chung12 ca chốt trước,36 trial/method; OSPF/BGP
  unsupported, Vietnamese không có B0. Snapshot hash/version/policy/tools cả hai
  lab, template504 trial và hai manifest-only tại runs/evaluation-readiness-20261111-01.
- BLOCKED vì thiếu24 reference/fault controls full evaluator hiện tại và gap
  eBGP scope giữa input mode: Vietnamese nói mọi link router, structured chưa
  có peering-scope field. Không tự sửa dữ liệu/prompt, không diễn giải thành lỗi
  model hoặc dùng eval output để tune. Dev pass thấp và ECMP/B0 coverage riêng
  không tự là blocker nếu phân loại/mẫu số được công bố đúng.
- Entry point evaluation_controls.py chỉ chạy reference/fault CLI hiện có, lưu
  logs/hashes và restore; sudo cần mật khẩu nên đã bàn giao lệnh Terminal riêng.
  Chưa chạy controls evaluation mới. Sau completed vẫn cần xử lý parity rồi mới
  chuyển READY. run_official_evaluation.sh chuẩn bị structured→Vietnamese có gate
  BLOCKED/snapshot/restore, chưa thực thi. Dự kiến504 trial,432 Qwen trajectory,
  tối đa1872 generation, repeat3; thời gian kịch bản dev khoảng25h đến92–99h khi
  agent dùng hết budget, chưa bao gồm mọi chi phí tool/lifecycle/B0.
- 80 tests đạt, bash -n và CLI/manifest-only đạt, preflight runner/tool/model
  metadata/SyNET checkout/image đạt. Không gọi Qwen eval/solver eval, không sửa
  benchmark/evaluator/execution policy, giữ lịch sử và Git index; diff check đạt.


## Evaluation controls đã hoàn tất — 2026-11-12

- runs/evaluation-controls-official-01 completed, first_error=null;24/24 reference
  pass đủ syntax/Batfish/lab,24/24 fault fail đúng target, không env error. Đã đọc
  48 result/evidence và deep restore; six-destroy/triangle-reset đều pass.
- Đã đóng blocker thiếu reference/fault full evaluator. Code/protected snapshot/
  dữ liệu/Git index khớp; output cũ giữ nguyên. Review dẫn xuất riêng:
  runs/evaluation-controls-review-20261112-01/review.json và decision.json.
- [Readiness cập nhật](phases/evaluation-readiness.md) vẫn BLOCKED duy nhất do
  parity eBGP: Vietnamese yêu cầu mọi link router, structured chưa explicit scope.
  Chưa sửa dữ liệu/prompt/schema hoặc đổi kết luận thành READY; gate chính thức
  giữ đóng. Cần thống nhất thiết kế hai mode và freeze phù hợp trước benchmark.
- Không Qwen eval, không rerun lab, không commit/push; chỉ cập nhật tài liệu và
  lưu review. diff check đạt; không lặp tests khi chỉ sửa báo cáo.


## Gỡ blocker peering eBGP — READY, 2026-11-12

- Đối chiếu đủ6 eval +2 dev eBGP:7 router links đều liên AS,14 đầu peer/case;
  reference đủ peer và EXPORT out trên mọi peer; live eval reference14/14 peer
  check pass/case. Không mâu thuẫn intent/oracle/reference; giữ chiều traffic,
  prefix deny và regression inventory từng ca. [Bảng/evidence](phases/ebgp-peering-parity.md).
-8 public eBGP thêm structured peering_scope/endpoints và làm rõ câu Vietnamese;
  schema/generator đồng bộ. Không sửa các nhóm khác, oracle/reference/fault,
  evaluator, prompt/model/options.81 tests,32 schema/contracts, payload hai mode
  và context đạt (max2104 token). Split24 eval/8 dev không đổi.
- Evidence controls24/24 reference/fault reuse có proof evaluator-relevant hashes
  không đổi, reference frozen configs khớp và public diff chỉ clarification;
  runner không yêu cầu rerun vì public-byte change. Không bỏ check hoặc sửa run cũ.
- Freeze mới runs/evaluation-peering-parity-20261112-01 có decision READY,
  snapshot/provenance và hai manifest-only theo hash mới; official script trỏ
  gate mới. Giữ v1/topology cũ/2048/context8192/repeat3,504 trial như kế hoạch.
- Chưa chạy benchmark chính thức/Qwen eval/solver eval/lab mới, không commit/push;
  index và artifact cũ giữ nguyên; git diff --check đạt.


## Khởi chạy đánh giá chính thức — chờ Terminal sudo, 2026-11-12

- Người dùng đã cho phép thực thi. Preflight mới tại
  runs/evaluation-official-launch-preflight-20261112-01/summary.json: freeze,
  manifests, dữ liệu/code/index hashes, reference/fault evidence và script khớp;
  prompt v1/model digest/options2048/context8192/repeat3 giữ nguyên. Tool/model
  metadata hiện tại đạt, không runner khác, hai output chính thức chưa tồn tại.
- Structured B0/B1/A1/A2:24×3×4=288 trial; Vietnamese B1/A1/A2:216 trial.
  Tổng504 trial,432 Qwen trajectory, tối đa936 generation/mode,1872 cả hai.
  B0 có36/72 trial thuộc12 ca chung,36 unsupported dự kiến được giữ riêng.
- Sudo yêu cầu mật khẩu nên chưa có generation/benchmark mới. Bàn giao Terminal
  chạy sudo bash scripts/run_official_evaluation.sh; giữ root cho cả hai mode,
  log console riêng bằng mktemp, marker OFFICIAL_SCRIPT_EXIT và exit-code.txt.
  Chưa có số liệu chính thức để tổng hợp. Sau khi người dùng chạy xong sẽ đọc
  actual results/manifest/round/restore trước khi báo, không tự resume/retry.
- Không sửa script/settings/freeze để khởi chạy; index/lịch sử giữ nguyên,
  chỉ cập nhật tiến độ và lưu preflight; git diff --check đạt, không commit/push.


## Official launch-01 lỗi trước Qwen — chuẩn bị retry, 2026-11-12

- Log runs/evaluation-official-launch-swLAfpor/console.log: trial đầu
  evaluation_static_01-B0-0 lỗi git diff --binary exit129 dưới sudo. Checkout
  cùng path đọc Git bình thường bằng user; khác biệt quyền/trust Git dưới root
  là nghi vấn cần preflight đúng ngữ cảnh, chưa khẳng định chỉ từ error129.
  B0 chưa solver,0 summary hoàn tất,0 Qwen generations; results=[]; restore thật pass.
- Giữ nguyên output structured-01 và trial dở, Vietnamese-01 chưa tạo. Không
  resume vì runner từ chối trial dở không có summary. Explicit infrastructure
  retry sang structured-02/Vietnamese-02, parent/reason tại
  runs/evaluation-official-retry-preparation-20261112-01/retry.json; không best-of.
- Freeze/source/evaluator/model/data/index không đổi. Launcher dẫn xuất chỉ đổi
  output IDs và thêm root Git preflight kiểm top-level/commit/diff hash trước
  benchmark. safe.directory chỉ exact checkout trong env của phiên lệnh sudo,
  không global Git config/sudoers. Nếu preflight không đạt thì chưa thu số liệu.
- run-from-terminal.sh là child bash, ghi log và exit-code.txt, luôn chờ Enter
  cuối để thấy lỗi. Đã bash -n cả hai script. Chưa chạy retry vì cần mật khẩu
  sudo; không commit/push, diff check đạt.


## Retry-02 vẫn lỗi Git — sửa lớp launcher, 2026-11-12

- Log runs/evaluation-official-retry-launch-49X95esB/console.log: root Git
  preflight pass nhưng benchmark B0 child Git diff exit129 ngay trial đầu.
  Structured-02 results=[],0 summary hoàn tất,0 Qwen calls; restore pass.
- Launcher dẫn xuất còn sudo lần hai trước benchmark, tạo ngữ cảnh môi trường/
  quyền khác preflight (có thể mất GIT_CONFIG_* và đổi SUDO_UID). Lệnh trước chưa
  loại lớp này; không phải lỗi model/candidate hoặc bằng chứng lỗi evaluator.
- Chuẩn bị mới runs/evaluation-official-retry-preparation-20261112-02/: chỉ một
  outer sudo, launcher root export exact safe.directory trong phiên lệnh, gọi
  pinned interpreter trực tiếp; preflight kiểm cùng chuỗi Python→Python→Git,
  top-level/commit/diff hash trước model/solver. Không global config/sudoers.
- Output retry mới structured-03/Vietnamese-03, parent cả01/02 và lý do trong
  retry.json; giữ partial trials, không resume hay ghi đè. Experiment/evaluator/
  dataset/prompt/model/settings và freeze không đổi. Chưa ảnh hưởng so sánh vì
  chưa có solver hoặc Qwen output ở hai run lỗi; không chọn best-of.
- bash -n và child Git check bằng user đạt, static launcher kiểm không nested
  sudo, đúng một outer sudo. Root child preflight còn chờ Terminal (không nhận
  user test là bằng chứng root đã pass). Wrapper vẫn log/exit code +pause Enter.
  Index giữ nguyên; diff check đạt; chưa chạy lại benchmark, không commit/push.


## Structured chính thức hoàn tất; Vietnamese BLOCKED — 2026-11-12

- Audit primary `runs/evaluation-official-structured-continuation-02/`: đủ288/288
  (24ca×4method×3repeat),191 summary từstructured-03,64 continuation-01,33 mới;
  255 symlink hợp lệ, không thiếu/trùng/lệch summary/results/record/evidence.
  Manifest bằng freeze parity;391 file hashes và Git index khớp, không sửa index.
- B0 pass18/unsupported36/env18; B1 pass3/fail51/env18; A1 tương tựB1;
  A2 pass3/fail38/env31. B0 common12ca/36trial được giữ; chỉ18 paired-scoreable
  vớiB1/A1 và15 vớiA2. Qwen chỉ pass static01 cả3repeat, không thêm pass sau sửa.
- Đếm lại85 environment_error:76 Batfish connection refused (72path+4BGP),
  6parser coverage (3static next-hop/32,3no bgp deterministic-med),3BGP
  Batfish/lab disagreement. Giữ nhãn/artifact gốc; không retry hay đổi evaluator.
- Restore đúng run cuối:17:41:10 six destroy pass2/2command;17:41:27 triangle
  final restore pass89/89command; restore pointer/results ghi sau record cuối.
  Lúc20:25+07 không runner; Batfish exited143, OOMKilled=false, endpoint exit7.
  Không suy nguyên nhân dừng chỉ từexit143. Runtime evidence local tại
  `runs/evaluation-structured-review-20261112-01/runtime-readonly.json`.
- Vietnamese continuation-01 manifest đúng freeze,0/216 summary, linked=[];
  chưa sinh/gọi mode này. Shared evaluator hỏng và launcher rule chặn env nên
  **BLOCKED**, không chỉ thiếu sudo; chưa phục hồi dịch vụ/replay. Cần kiểm
  container pin, endpoint+PyBatfish và quyết định hạ tầng riêng, giữ primary results.
- [Báo cáo đủ nhóm/mẫu số/chi phí/paired bootstrap](phases/official-structured-evaluation-20261112.md);
  script/bảng nhỏ ở `results/official-structured-20261112/`. Bootstrap10000 seed539
  theo ca trong nhóm; env và CI scoreable có mẫu số rõ, không gộp216trial độc lập.
- Không structured rerun, không Vietnamese, không commit/push. Danh sách file
  đề xuất hai commit được lưu riêng; giữ prompts giao việc/raw log/runtime local.
  Các ghi chú “chưa chạy chính thức” ở mục trước là lịch sử trước các run trên.


## Audit bộ chấm và khôi phục Batfish — 2026-11-12

- Đã đối chiếu85 terminal env bằng case/method/repeat/round/time/path:76refused,
  6parser,3disagreement giữ nguyên. Query cuối structured-03 là eBGP03 A2 repeat2
  round1 lúc10:34:11; continuation-01 có43/43 lần gọi Batfish refused,
  continuation-02 có33/33. CSV và session boundaries ở báo cáo audit riêng.
- Journal xác minh Docker dừng12:42:33 trong shutdown máy12:42:43; đúng
  container Batfish exit143, OOMKilled=false, policy no. Sau các boot13:03,14:32,
  17:14 không start lại trước continuation. Runner cũ thiếu readiness/startup và
  vẫn tiếp trial sau env; không quy nguyên nhân chỉ từ143. Docker events cũ rỗng;
  journal/wtmp còn, người/process yêu cầu shutdown chưa xác định.
- Đã start existing image/container đúng pin;21:12:52 user/pinned venv query thật
  version/initIssues/routes dev reference pass. Không đổi restart policy/global
  config. Guard mới kiểm readiness trước trial, dừng campaign sau exception
  batfish_environment, lưu incident+restore; grader/prompt/settings không đổi.
- Batfish-only run mới11checks:4/4reference/fault assertions đạt,11/11không lỗi
  transport. Parser static/optional-BGP còn; BGP03 vẫn Batfish pass khác lab cũ.
  eBGP04 A2 repeat2 round2 lộ parser gap sau recovery, giữ riêng sensitivity.
- Plan full replay8checks đã khóa:4candidate nguyên byte từhai continuation +
  2reference+2fault, root readiness/isolation/deep restore. Sudo cần mật khẩu;
  full lab/root/restore mới NOT_RUN. Terminal script/log/summary ở
  [audit bộ chấm](phases/official-evaluator-audit-20261112.md). Không Qwen.
- Vietnamese **BLOCKED**: chờ full replay/root, quyết định coverage/disagreement
  và policy chuyển pha vì primary85env vẫn giữ. Source vận hành đổi hash;
  operational-freeze-20261112-02 chỉ proposal BLOCKED, không resume Vietnamese
  manifest cũ. Mọi field ngoài hashes và các file grader đều không đổi.
- Bổ sung tối thiểu đề xuất:36B0/B1 outage chỉ regrade candidate;40agent outage
  còn195repair chưa sinh,9A2coverage/disagreement còn33repair; nếu candidate
  không full pass thì whole-trial rerun chỉ khi được phép, new ID/parent/reason,
  không nối từ vòng cũ hoặc thay primary. Chưa thực thi ngoài11Batfish-only checks.
-87unit/contract tests, compile, manifest-only,bash-n đạt;git diff --check đạt.
  Giữ nguyên index/primary results; cập nhật danh sách file đề xuất commit,
  chưa commit/push/Vietnamese/full structured.


## Replay bộ chấm chính thức đã kiểm chứng — 2026-11-13

- Người dùng chạy live-01 theo preparation-02; review độc lập xác nhận8/8
  assertions đúng kỳ vọng,exit0,first_error=null.2reference pass,2fault fail
  đúng property/device ở cả lab/Batfish.4candidate: B0path01pass; A2path04
  vàB1path06fail; A2eBGP04 vẫn parser environment_error,không còn outage.
- Root readiness03:08:11+07:EUID0,pinnedvenv/version/endpoint đúng,query thật
  initIssues+routes đạt. Candidate gốc và evaluated configs khớp hash.
- Restore mới:six destroy03:13:16pass2/2command;triangle reset03:13:32pass
  89/89command. Protected/index/code/candidate bytes khớp plan; primary
  results không đổi, không thiếu evidence được trỏ.
- Đóng blocker thiếu sudo/root/small full replay. Vietnamese vẫn **BLOCKED**
  do coverage/disagreement và quyết định policy/operational freeze chưa chốt;
  không biến replay expected-assertion pass thành primary candidate pass.
- [Kết quả review](../results/official-evaluator-audit-20261112/live-replay-review.json)
  và [audit cập nhật](phases/official-evaluator-audit-20261112.md). Không gọi
  Qwen/Vietnamese/full structured, không thay index hoặc commit/push. Chỉ
  cập nhật tài liệu/bảng nhỏ,giữ87unit/contract tests trước đó;diffcheckđạt.


## Rà chín lỗi và chuẩn bị phục hồi76outage — 2026-11-13

- Đối chiếu9original round,63cặp property; snapshot dựng lại byte-equal,
  raw FRR RIB/BGP và Batfish rows giữ đủ thông tin, không tìm thấy Python
  parser loss.6grammar coverage và3model-vs-unconverged-lab giữ env.
  Prefix/protocol/chiều traffic cùng input; lab convergence timeout vàpeer
  Policy/Active/Idle khác trạng thái mô hình Batfish. Không sửa grader/oracle.
- Thêm fixture output thật19,5KB và regression tests;91unit/contract tests đạt,
  gồm resume skip→real-path pretrial guard contract. Chuẩn bị live startup/
  resume API-loss smoke qua main runner, synthesis fixture từB0savedcandidate,
  không solver/model; finally restart Batfish + labrestore. Chưa chạy:sudo cần
  mật khẩu. Plan `runs/benchmark-guard-preparation-20261113-02/plan.json`.
- Cả36B0/B1 đủcandidate/evaluated configs/raw solver hoặc response;0thiếu.
  40agent record liên tục,36dừngr0,3r1,1r2,còn195repair chưa sinh,không suy
  kết quả. Exact plan76 tại evaluator-resolution-preparation-20261113-03.
- Reuse4verified sensitivity cùng candidate/grader/input; còn17B0+17B1+38
  candidateagent cần chấm. Ba group scripts chỉ regrade savedcandidate, chưa
  thực thi.40whole-trial command arrays cóparentrepeat mapping,NOT_AUTHORIZED;
  không tính thành repeat mới hoặc nối model từ vòng dở.
- Vietnamese **BLOCKED**: cần quyết định phase gate giữ semanticenv hay grader
  extension cócalibration, cộng liveguard smoke; không thay288primary/85env.
  Không tạo Vietnamese READY manifest hoặc resume cũ.3helper source mới,
  grader/prompt/model/dataset không đổi;source delta lưu riêng.
- [Báo cáo và lệnh Terminal](phases/evaluator-resolution-20261113.md);bảng nhỏ
  ởresults/evaluator-resolution-20261113/.compile/bash-n/diffcheckđạt,index
  giữ nguyên;chưa Qwen/Vietnamese/full structured/commit/push.


## Guard startup/resume đã kiểm chứng thật — 2026-11-13

- Live `runs/benchmark-guard-live-20261113-01/` pass đúng2scenario; review
  độc lập đối chiếu incident/realquery/evaluator/restore/hash,không chỉ summary.
  Fresh start chặn trước trial;resume skip summary gốc,probe thật dướiroot rồi
  ghi Connection refused sau stopBF và dừng trước repeat2.0solver/modelcall;
  synthesis duy nhất là fixture savedcandidate,không tính vào benchmark.
-4deeprestore pass,182/182commandexit0. Batfishfinallyrecovery04:50:24+07
  đúngpin/root/endpoint/version/query20routes. Primary288/index/code/protected
  giữ nguyên,không runner khác khireview.
-[Review](../results/evaluator-resolution-20261113/guard-live-review.json).
  Đóng blocker liveguard;Vietnamese vẫn **BLOCKED** chỉ còn quyết định nhóm
  phasegate giữsemanticenv hoặc grader extension/calibration/freeze mới.
  Không regrade76 hoặc rerunagent/Qwen/Vietnamese;không commit/push.
  Chỉ cậpnhật tài liệu/bảng nhỏ;91tests trướcđó,diffcheckđạt,indexkhôngđổi.

## Vietnamese độc lập — 2026-11-13

Người dùng đã chấp thuận phase gate riêng Vietnamese, giữ conservative grader và
mọi nhãn primary structured. Quyết định BLOCKED vì structured env ở các mục cũ
được thay bởi readiness độc lập; không hồi tố grading. Freeze02/manifest mới đã
chuẩn bị; 0/216, chưa gọi model. Blocker hiện tại: sudo cần mật khẩu để root
real-query/preflight. Controls/hash/parity và live guard được reuse có đối chiếu;
91+3unit/contract tests đạt. Không runner khác, lock khả dụng, diff check đạt.
Lệnh Terminal/log/output/dừng-resume, hai bảng và commit lists tại
[handoff Vietnamese](phases/vietnamese-independent-20261113.md).
Giữ nguyên288structured và kế hoạch phục hồi76 riêng; không regrade/rerun,
không thay Git index, commit hoặc push. Chưa có restore mới vì chưa chạy lab.

## Khôi phục Vietnamese sau mất điện — 2026-11-13

- Xác định đúng launcher freeze02 và run `evaluation-official-vietnamese-independent-02`,
  log 20261113T113540 kết thúc giữa static03 A1 repeat2, có NUL cuối log.
  Không runner hoạt động, lock khả dụng. Không nhầm với Vietnamese continuation cũ.
- Audit giữ25/216: B1 9(3pass6fail), A1 8(3pass5fail), A2 8(3pass5fail).
  Một trial dở `evaluation_static_03-A1-2`, thiếu summary và nhiều JSON không đọc được;
  restart từ generation0. Chưa bắt đầu190: B1 63/A1 63/A2 64. Không retry terminal fail/env.
  Summary identity/status/budget/rounds/request hashes/raw response/JSON/evidence kiểm đạt
  ở25trial;12604artifact hashes lưu local. Thiếu results/restore cuối không làm hỏng25trial.
- Continuation mới `runs/evaluation-official-vietnamese-power-continuation-01`, manifest
  byte-equal,25symlink nguồn; không copy preflight dở. Audit/lý do/danh sách đầy đủ tại
  `runs/vietnamese-power-recovery-20261113-01/audit.json`.399hash source/input, controls,
  promptv1/context8192/output2048/modelpin/repeat3/5repair và index khớp freeze02.
- Docker hoạt động sau reboot, triangle còn6container; chưa nhận là clean lab.
  Khởi động đúng Batfish container pin, realquery pinned venv/user 14:42:38+07 pass,
  initIssues trống/routes20. Ollama0.40.16 đã start local, metadata/modeldigest pass.
  Root readiness và deepreset/restore chưa chạy: sudo yêu cầu mật khẩu.
- Launcher recovery kiểm lại hashes/manifest/index, root realquery/model, sixdestroy và
  clean_base rồi mới vào campaign readiness/guard hiện có. Không thay evaluator/runner,
  source freeze hoặc prompt. API-loss guard giữ nguyên. bash-n/manifest-only/verify25
  và git diff --check đạt; chưa gọi model mới, chưa đủ216 hoặc finalrestore.
- Lệnh Terminal, output/log/progress/resume tại
  [handoff khôi phục](phases/vietnamese-power-recovery-20261113.md).
  Giữ nguyên output gốc, structured và Git index; không commit/push.

### Sửa recovery lab trỏ topology rỗng — 2026-11-13

Lần chạy Terminal14:44 đã qua root Batfish/model/manifest và sixdestroy, nhưng
clean_base bị guard chặn:6ownedtriangle containers trỏ candidate.clab.yml của
static03A1repeat2 đã0byte; containerlabdestroy theo topologybase trả0 nhưng
không xóa container. Không có generation mới, vẫn25summary hợp lệ.
Bổ sung helper local `runs/vietnamese-power-recovery-20261113-01/orphan_cleanup.py`:
chỉ khi mọi container qua ownership guard và cùng trỏ đúng file0byte của trial
hỏng mới xóa từng inspected ID, lưu plan/command/evidence; không sửa file gốc.
Sau đó dùng clean_base và kiểm pass trước campaign gate.2offline branch checks,
bash-n,verify25,diffcheck đạt; chưa kiểm dọn/reset thật vì cần sudo Terminal.
Không đổi frozen source/evaluator/manifest/index hoặc structured. Chạy lại cùng
launcher, giữ log lần lỗi. Chưa tuyên bố lab restore hoặc216complete.

### Tiến độ live và dừng để tắt máy — 2026-11-13 16:01+07

Recovery orphan và cleanbase live14:47 pass; campaign PID13291 chạy1h13m50s.
Sơ bộ46/216terminalsummary(25reuse+21mới):B1 16,A1 15,A2 15;9pass36fail1env.
Đangstatic06A1repeat0,170chưahoàntất. Đây là snapshot tiến độ, chưa full audit.
Ước lượng theo21trialmới khoảng10giờcòn lại; nhómOSPF/eBGP/path chưa đo nên
sai số lớn. Không retryenv. Helper local stop-and-poweroff.py chỉ gửiINT đúng
Pythoncha, chờthoát/restoremới pass/summaryidentity trước sync+systemctlpoweroff;
chỉ syntaxcheck, không thực thi tắt máy trong phiên agent. Resume cùnglauncher
sau boot sẽ start dịch vụ và kiểm rootreadiness/reset trước model. Không sửa
frozen source/index hoặc dừng campaign khi chỉ hỏi trạng thái.

## Kết quả vòng sửa BGP v5

Hai vòng A2 đã hoàn tất, 302/316giây; cả hai vẫn syntax fail ở R1
vì self-neighbor. Feedback đã chứa chẩn đoán địa chỉ cục bộ; không phải
feedback bị thiếu. Không chạy lab với candidate lỗi. Không chọn v5 mặc định.
[Bằng chứng](../results/dev-v4-20261117/bgp-v5-repair.json).

## Lệnh tiếp theo sau sửa gate — 2026-11-17

Đã chuẩn bị `bash ops/run_bgp_policy_repair.sh`, không sudo: hai candidate v8,
mỗi ca một sửa A2, cùng initial payload/model/options. Feedback lấy từ FRR
calibration đã đạt, đúng version, source/input/candidate hash và command evidence;
không dùng lỗi prefix chung cũ hoặc oracle. `--check` đã thử không generation.
Run mới tại `runs/bgp-policy-repair-v2-20261117/generation`, log terminal cùng
thư mục cha; launcher giữ run cũ, chặn ghi đè và không tự áp cấu hình lên lab.
Đây là diagnostic mới, không tiếp nối hoặc thay số liệu benchmark chính thức.

## 2026-11-20 — BGP plan opt-in có giới hạn

Đã đọc lại PDF nộp/A1; xác định BF image-label source và hash trùng FrrConversions, chưa suy binary semantics. Thêm IR/schema/renderer, sender-export grader, history2/stagnation và launcher checkpoint2call/phiên. 186 tests pass; hai renderer positive qua FRR/BF offline, policy đảo fail, sender-allow/receiver-deny legacy offline pass. Người dùng đã chạy root:10/10control đúng kỳ vọng;1call pilot B1 IR/syntaxpass, labfail/BFcoverageerror, restorepass;5trajectory chưa sinh. [Báo cáo chính](phases/bgp-plan-study-20261120.md).

## 2026-11-21 — kiểm tra BGP01 hybrid

3/6trajectory quan sát:3coverage environment_error,0fullpass,0repair. Cùng input/options và candidate; không sinh lại các lượt đã đóng. Chuẩn bị launcher hoàn tất BGP02, giữ freeze và trần26call; root cần mật khẩu Terminal. [Báo cáo](phases/bgp-plan-study-20261120.md).

Cập nhật kết thúc21/11: Pilot hybrid BGP đã hoàn tất6/6: IR/syntax6pass, lab6fail, final6coverageerrors,0repair; restorepass. Đóng đợt thử, không retry. [Kết luận và handoff](phases/bgp-plan-study-20261120.md).

## 2026-11-21 — nghiên cứu public precheck và một sửaA2

Đã triển khai opt-in necessary checks/feedback, không đổi pipeline cũ. Replay10control+6savedIR:2positive khôngbịbác,5negative trongscope bịbắt,3exportnegative đểmandatoryverifier chấm. 207testsuite+3probe guard+3root replay guard testspass. MộtA2call5138/1767token đã đổi14exportattachments, precheck/syntaxpass; BFcoverageerror, chưafullpass. Rootlabmộtcandidate đã chuẩn bị; giữtoànbộpilot/primary. [Kết quả và bằngchứng](phases/bgp-plan-study-20261120.md).

Cập nhật lab nghiên cứu21/11: candidate sau1A2diagnostic có hai chiềuH1↔H3 và hội tụ fail→pass; regressionH2leak bịadvertised-routes/policytester bắt, BFv5coverageerror và2bất đồng vẫngiữ. Restorepass, khônggenerationthêm. [So sánh](../results/bgp-public-precheck-20261121/lab-comparison.json).

## 2026-11-22 — BGP02 full verified PASS trong chuỗi diagnostic

Đã sửa H2 và coverage: H2 policy-only giữ native lab/export pass; proposal full-IR coverage bị bác vì đổi policy; origin-update contract giữ state và áp literal model update, final syntax/scope/BF/lab/export PASS, 0 disagreement, restore pass. 245 unit/contract tests pass; 189 artifact/237 evidence references/181 final checks có hash. Đây là một ca dev, không đổi pilot/primary hoặc kết luận phương pháp tổng quát. [Proof](../results/bgp-policy-and-coverage-20261121/full-pass-proof.json), [report](phases/bgp-plan-study-20261120.md), demo chỉ đọc: `python3 scripts/demo_bgp02_fullpass.py`. Chuẩn bị8dev inventory nhưng chưa launchable trước controller/common contract freeze.

Bổ sung bàn giao22/11: 245tests pass, proof205artifact/237evidence references/181checks; viewer chỉđọc đãtest trênbundle giải nénởworkspacekhác. Archive local~153KiB, khôngweights/venv/toànruns; khônggọiđó làfresh-host labreproduction. [Receipt](../results/bgp-policy-and-coverage-20261121/bundle-receipt.json).


## 2026-11-22 — controller object-update BGP dùng chung

Thêm fixed object update/schema/controller và runner checkpoint riêng; A1/A2
cùng repair schema, A1 literal FAIL; B1 một call; history2, semantic-cycle stop,
max5 repairs, không tự retry inflight. 108 BGP tests pass (9 tests mới), 10
control materialization byte-exact, hai initial context preflight đạt. Chưa gọi
model hoặc chạy root lab; sudo cần mật khẩu. Manifest riêng chuẩn bị 18 BGP
trajectories, không nhận là đủ8dev/72. Bước tiếp: Terminal chạy
`bash ops/run_bgp_object_study.sh calibrate`, xem control/restore trước generation.
[Báo cáo chính](phases/bgp-plan-study-20261120.md#controller-object-update-cố-định--2026-11-22).

Calibration object-controller lab đã hoàn tất:10/10 đúng kỳ vọng (2positive pass,8negative fail),0disagreement,restorepass,0modelcalls. Launcher run/resume bổ sung khởi động loopback Ollama trước generation. [Evidence](../results/bgp-object-controller-20261122/calibration.json). Bước tiếp: `bash ops/run_bgp_object_study.sh run`, tối đa2calls/phiên.

Object-controller session đầu:2calls cùngcandidate,2coverageE,labfail,0repair,restorepass. Đãđịnhvị v1 dừngmọiE nên chưa kiểmđượcrepaircontract. Không retry/đổiverdict; khuyếnnghị eligibilityversionriêng trướcgenerationtiếp. [Review](../results/bgp-object-controller-20261122/first-session-review.json).


## 2026-11-22 — mixed eligibility v2 đã kiểm chứng offline

Thêm policy riêng cho nativeFAIL có evidence đồng thời knowncoverageE; giữ
verdict/grader, cùngschemaA1/A2, khôngrepairoutage/parser/coverage-only. 112BGPtests
pass; payloadA1/A2 thật6703/7442tokens fit. Run diagnosticBGP01 riêng đã chuẩn bị,
reuse savedinitial +10controlhashverified, chưageneration/rootlabmới. Root cần
mật khẩu: `bash ops/run_bgp_mixed_study.sh run` (tốiđa2repaircalls/phiên).
[Readiness](../results/bgp-mixed-controller-20261122/readiness.json).


Mixed-v2 đã đóng:2repaircalls A1/A2 trả plan y nguyênparent,stagnated sau1repair,
0fullpass; messageskhác/optionsgiữ, literalapplierđãđốichiếu;labfail/BFcoverageE,
restorepass. Nativefeedbackđãđượctruyền đúng nhưng không códecisionchange. Không
chạy lại hoặc nội suy2–5. [Summary/hash/cost](../results/bgp-mixed-controller-20261122/completed.json).


## 2026-11-22 — đã thực hiện đối chứng 7B object-repair

Đúng2new7Bcalls, cùng4Bpayload trừtagmodel: A1plan y nguyênparent; A2chạm3072
outputtokens,done_reasonlength,JSONschemafail. Không cải thiện diagnostic;
0newlab,khôngcầnrootreplay. Sửa counter7B multi-system theo sourceOllama,
auditA1savedoutput khôngregenerate; giữrunmismatch. Model7B chạy được trên
RAM23GiB/GPU4GiB, snapshotVRAM2.76GB. 119BGPtestsPASS; stagingcũgiữ.
[Summary/hash/cost](../results/bgp-object-7b-paired-20261122/summary.json).


## 2026-11-22 — action contract đã có output hợp lệ, semantic chưa đạt

Triểnkhai literal atomic action-by-ID;125BGPtestsPASS. Một7BA2call4223/653tokens,
API96.937s:13actions/schemaPASS/renderedsyntaxPASS, đổi thật config nhưng sai4ASN
vàremoteASN,scopeFAIL. Đãchặnreplayprepare,0lab/0Batfish saugate,khôngroot cầnchạy.
Không merge actionđẹp hoặc tựsửaASN. Max1call diagnostic đãđóngâm;
[summary/hash](../results/bgp-actions-20261122/summary.json), báo cáo chính giữ
phânbiệt outputlength cải thiện với routingcorrectness chưađạt.


## 2026-11-22 — public guard đã chặn regression; sửa được ASN trong đề xuất

Thêm atomic public guard và feedback, 130 BGP tests pass; audit10fixtures.
Một A2 call sửa 4 device ASN +2 remote ASN trong transaction bị bác; necessary
errors9→3. Continuation đóng băng max2 nhưng call đầu lặp candidate nên dừng
stagnated; không sinh call2. Export vẫn none, cả transaction bị bác toàn bộ,
0accepted/0lab/0fullpass; không ghép action tốt. Tổng2calls mới, API208.690s.
[Summary/hash/cost](../results/bgp-action-guard-20261122/summary.json).


## 2026-11-22 — qualified export witness và reproducer

Thêm witness theo device/peer/direction/policy, phân biệt IRtrace với quảngbá
thực;133BGPtestsPASS. Một7BA2call6666/762token,API121.584s:14/14export vẫnnone,
3publicfailures,transactionrejected;R1originate đổi nhưng chưa verifiednative.
0accepted/0lab/0fullpass. Đã chạy reproducer khôngmodel/sudo/Docker và tái tạo
chính xác savedreport. [Summary/hashes](../results/bgp-export-witness-20261122/summary.json).


## 2026-11-22 — inline-policy và field-edit đạt các gate offline đầu

Model7B đã chọn13exportpermit thaynone; sửa adaptercapacity có v2/v3 riêng,
chỉ fold policy tương đương và render router-local, không sửa networkchoices.
Controls10cũ unchanged; global9positive BFpass/global10deny BFfail. Model từng
sửa sai peerIP; actionfield-only cuối tự đổi đúng10.6.7.1. Candidate guard/
syntax/scopePASS, BFcoverageE +predictedfailures; lab/export pending.
148BGPtestsPASS;4newcalls/API450.216s; primary/grader/stagingcũgiữnguyên.
[Summary](../results/bgp-inline-policy-20261122/summary.json). Terminal tiếp:
`bash ops/run_bgp_inline_lab.sh` (0generation,1candidate,log/restore).


## 2026-11-22 — inline lab đã kiểm tra và tách lỗi import/coverage

Lab xácnhận14BGPsessionsEstablished/FIBstable/H1→H2pass, cònH3thiếu5router;
restorepass.2BF/labdisagreements giữnguyên; exporttesterBGP01n/a, không suy
quảngbáđúng. Native-backedA2repair mới1call/API240.414s trảplan y nguyên,
không replaylab.151BGPtestsPASS.3manualcounterfactuals táchimportH3 vàcoverage:
import-onlyE,coverage-onlyFAIL,bothBFofflinePASS. Không gộpcontrol thànhmodelpass.
[Summary/hashes](../results/bgp-inline-native-review-20261122/summary.json).


## 2026-11-24 — model sửa đúng hai rule import H3

Thêm rule-edit theo peer/prefix, giữ nguyên policy của peer khác dù dùng chung.
155BGPtestsPASS. Một7BA2call4208/156tokens/API36.565s tự chọnpermit choH3 ở
R1←R6/R5←R6;5BFprefixH3checksPASS, guard/syntax/scopePASS. BF vẫncoverageE và
predictedH2/traffic0fail, chưafullpass. Không dùngmanualcontrollàmoutput.
[Evidence](../results/bgp-rule-repair-20261124/summary.json). Rootlab riêng đã
prepare/check: `bash ops/run_bgp_rule_lab.sh` (0generation,1candidate,restore).


## 2026-11-24 — lab xác nhận model đã sửa được H3

Fullrulelab syntax/scope/labPASS,5H3prefixchecksPASS,restorePASS. BFvẫnE với
2disagreementR2H2/traffic0,exportno-ban n/a. Một7Bcoverage-onlyadaptation
3844/356tokens/API59.934s giữnguyên6originatearrays;0decisionchange nênkhông
replaylab.158BGPtestsPASS;scopeguardbảo vệpolicy/peer/ASN,không tựxóaprefix.
[Nativepass và giới hạn](../results/bgp-rule-native-pass-20261124/summary.json).

## 2026-11-24 — prefix witness và controller8dev

Hai diagnostic7B mới đều remove+add R2/H2, candidate không đổi, BFvẫnE;
không replay lab cho no-op. Thêm witness route native và literal prefix opsv4.
Controller `dev-hybrid-plan-or-edit-v1` đã triển khai và prepare72trajectory
trong `runs/dev-hybrid-20261124-02`;8context preflight đạt.159BGPtests và
9hybrid/controller tests đạt;5graderhash giữ nguyên. Chưa calibration/freeze,
chưa trajectory mới. Terminal sudo: `bash ops/run_dev_hybrid.sh calibrate`.
[Kết quả, phần thiếu và lệnh dừng/tiếp tục](phases/bgp-plan-study-20261120.md#tiếp-tục-ba-mục--2026-11-24).


## 2026-11-24 — calibration hybrid hoàn tất, phương pháp đã freeze

Đã audit16result:8reference pass,8fault phát hiện đúng target,0E,0disagreement,
không thiếu evidence; restore pass và không inflight/lock. Freeze5484artifact
hash, manifest1f33691f6c721a3d525207d9d28f3030ed10d2425955d955ae08ee3b64d0e695.
0generation mới. Bước tiếp: `bash ops/run_dev_hybrid.sh run --max-calls 2`.
[Receipt](../results/dev-hybrid-calibration-20261124/summary.json).


## 2026-11-24 — hybrid phiên đầu:2/72trajectory

B1 vàA1 của dev_static_01 repeat0 đều full initial pass;0repair. Audit hash
messages/options giống nhau, candidate giống nhau, toàn bộ tool đạt, không
disagreement; freeze/evidence hash còn nguyên,restore pass,không inflight/lock.
Chưa có A2/BGP mới và chưa chứng minh tự sửa. Bước tiếp:
`bash ops/run_dev_hybrid.sh resume --max-calls 2`.
[Receipt](../results/dev-hybrid-first-session-20261124/summary.json).


## 2026-11-24 — hybrid4/72trajectory

A2 repeat0 vàB1 repeat1 của dev_static_01 cùng initial pass; tổng4pass/0fail/0E.
Full tool verdict/hash đã audit; restore pass. Chưa có repair hoặc BGP mới.
[Receipt](../results/dev-hybrid-four-trials-20261124/summary.json).


## 2026-11-24 — hybrid dừng ở coverage ECMP,12/72trajectory

9pass/2fail/1E. Static02 A2 vòng3 đã qua syntax/scope, nhưng lab không chứng
minh all_paths khi FIB multipath; Batfish cũng fail path chiều H3→H1. Không
phải dịch vụ sập; giữ E,không đổi thành pass/fail. Restore pass,không inflight.
Resume tiếp ca/repeat kế tiếp,không sinh lại trajectory E hoặc nội suy vòng4/5.
[Evidence](../results/dev-hybrid-ecmp-stop-20261124/summary.json).


## 2026-11-24 — tiếp tục tự động qua điểm dừng đã review

Hiện15/72trajectory:9pass,4fail,2E. Static02 A2 repeat1 không chỉ là coverage:
lab không nhận probe H3→H1 trong khi BF dự đoán reachable. Cả3config giống
byte-exact repeat0. Giữ cả2E,không chọn kết quả thuận lợi.
Thêm supervisor vận hành riêng,không sửa runner/grader/feedback đã freeze:
`bash ops/continue_dev_hybrid.sh`. Chỉ tự tiếp tục khi điểm dừng mới đúng
Static02 A2 và hash config đã review; lỗi khác,restore fail,inflight hoặc
STOP đều dừng. Không retry/rescore/sinh lại lượt terminal. Mỗi phiên tổng
tối đa312call mới, tối đa72lần gọi runner con, có journal riêng. Dừng/status
vẫn dùng `bash ops/run_dev_hybrid.sh stop` và `status`. Supervisor đã kiểm
bằng artifact thật và hash/task âm tính; chưa chạy lab supervisor tại đây.
[Receipt](../results/dev-hybrid-supervisor-20261124/summary.json).


## 2026-11-24 — OSPF01 initial thiếu interface/address

19/72trajectory:9pass/6fail/4E. Raw config chỉ có OSPF/cost,không có ip
address; native CLI chỉ thấy IPv4 loopback, không có adjacency. Batfish E do
parse warnings eth3 referenced before definition. Giữ E,không ghép base vào
raw output,không đổi prompt/grader đã freeze. Supervisorv2 cho phép tiếp
qua đúng hash OSPF01 đã review; unknown hash/disagreement vẫn dừng.4real
artifact gatechecks đạt; chưa chạy thêm model/lab tại bước review. Receipt:
`results/dev-hybrid-ospf-stop-20261124/summary.json`. Tiếp tục cùng lệnh
`bash ops/continue_dev_hybrid.sh`; lượt terminal không sinh lại.


## 2026-11-24 — supervisorv3: nhận diện lớp lỗi OSPF đã review

20/72trajectory:9P/6F/5E. A1 OSPF01 cùng lỗi thiếu địa chỉ/eth3 warning nhưng
hash khác B1, nên whitelist hashv2 dừng. V3 kiểm hash artifact còn nguyên,
3router thiếu ip address, đúng4tool statuses,không disagreement,đúng2env
properties với mọi warning row chỉ eth3 undefined và evidence tồn tại.
4artifact-based tests đạt,bao gồm từ chối warning khác/hash sai/disagreement.
Giữ nguyên runner/grader/feedback/verdict đã freeze; chỉ vận hành tiếp ca độc
lập. Không retry/rescore hoặc cấp thêm vòng sửa cho trajectory E đã terminal.
Receipt:`results/dev-hybrid-supervisor-v3-20261124/summary.json`. Lệnh tiếp:
`bash ops/continue_dev_hybrid.sh`. Không đảm bảo lỗi mới khác lớp sẽ tự đi qua.


## 2026-11-24 — 46/72: đo được tự sửa OSPF02

15P/9F/22E;6repaired pass trên1ca OSPF02×3repeat×2agent, không phải6ca độc lập.
B1 cả3fail output contract(router-id);A1 literal FAIL sau2repair đạt fullpass,
A2 sau1repair đạt fullpass. Đã audit6finalresults,không disagreement. BGP01
A2 cả3terminal context_overflow_before_call: prompt12070+reserve3072+margin64
vượt12288,nên0repair thực sinh;không coi model đã thử sửa rồi thất bại.
BGP02 có native export/policy H2fail và BF origination coverage/disagreements.
Giữ nguyên E. Supervisorv4 chỉ thêm đúng hash fullconfig BGP02 đã review,
đúng5tool statuses và BF coverage env duy nhất; khác config/lỗi vẫn dừng.
4supervisor tests và artifact BGP02 check đạt,freezehash còn nguyên. Restore
pass. Receipt:`results/dev-hybrid-46-review-20261124/summary.json`.
Tiếp tục phần chưa chạy:`bash ops/continue_dev_hybrid.sh`.
Không đổi feedback/context/grader giữa campaign; tối ưu feedback phải sang
phiên bản dev mới, không cứu vòng chưa sinh hoặc ghi đè số liệu hiện tại.


## 2026-11-24 — supervisorv5: BGP02 tên policy khác, quyết định giống

48/72trajectory:15P/9F/24E. A2 đổi policy-1 thành bgp-policy-1 nên bytehash
FRR khác, nhưng semantic IR digest bằng B1/A1 đã review. Gate mới yêu cầu
semantic digest cố định và FRR lưu phải bằng exact pinned render(IR,public
base),cộng điều kiện5tool/BF coverage trước. Không sửa fileconfig/verdict.
7tests đạt:3artifact BGP02 nhận diện; ASN đổi/renderer mismatch bị từ chối;
unknown warning/disagreement OSPF bị từ chối. Frozen hashes còn nguyên.
Receipt:`results/dev-hybrid-supervisor-semantic-20261124/summary.json`.
Tiếp tục:`bash ops/continue_dev_hybrid.sh`. Không sinh lại trajectory terminal.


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

[Proof](../results/projection-native-completed-20261124/summary.json)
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

## Controller public-input thống nhất — 2026-11-25

Phiên bản `unified-public-bgp-v1` đã triển khai và khóa phương pháp cho pilot
2 ca BGP dev × B1/A1/A2 × 1 repeat: **6 quỹ đạo, tối đa26 call**, chưa gọi
model mới. Dùng Qwen3 4B pin digest; initial input/model/options/schema giống
nhau giữa ba phương pháp. Initial chọn đầy đủ ASN/peer/originate/policy từ
public topology/base, không lấy cấu hình parent của thí nghiệm lịch sử.
Renderer giữ interface/address public; không tự cứu quyết định mạng sai.

Hai agent có cùng repair union cố định (full plan, bảng policy/origin, hoặc
một policy có ID), tối đa5repair. A1 chỉ nhận literal `FAIL`; A2 nhận lỗi gốc
định vị trên object hiện tại. Kiểm context trước mỗi call; giữ raw/payload,
IR/config, token/time và verdict. Candidate lặp dừng stagnated; không chấm
lại candidate giống nhau để chọn verdict tốt. E/bất đồng chưa biết dừng phiên;
coverage đã có witness chỉ cho phép thử sửa, không chuyển E thành pass.

**Đã kiểm chứng offline:** 8 unit/contract tests đạt; 10 public necessary-guard
controls đạt;4 reference/fault controls được tái sử dụng sau đối chiếu nguồn,
cấu hình và evidence hash với calibration cũ. Guard pass không thay full
syntax/scope/lab/Batfish/export. Chưa xác nhận sức khỏe lab hiện tại; launcher
sẽ kiểm tra trước khi sinh. Chưa có kết quả hiệu quả model cho phiên bản này.

Receipt: `results/unified-controller-readiness-20261125/summary.json`.
Run: `runs/unified-dev-20261125-01`; giữ riêng primary/B0 và các diagnostic cũ.
Chưa mở rộng72dev hoặc eval. Sau pilot, xem terminal/error/repair cùng toàn bộ
chi phí trước khi quyết định đối chứng8dev.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev.sh run
```

Lệnh chạy trọn pilot đến điểm dừng đã chốt; cần mật khẩu sudo tại Terminal.
Không cần chạy lại calibration/campaign đã hoàn tất. Để dừng ở biên candidate
và restore, dùng Terminal khác:

```bash
bash ops/run_unified_dev.sh stop
bash ops/run_unified_dev.sh status
```

Chờ `safe_to_power_off: true` trước khi tắt máy. Tiếp tục bằng
`bash ops/run_unified_dev.sh resume`. Nếu mất điện giữa thao tác, inflight được
giữ để audit; không xóa marker, không tự sinh lại call chưa rõ kết quả.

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

## Feedback định vị v2 — 2026-11-30

Đã triển khai `unified-public-bgp-v2-located-errors` ở module/runner riêng;
không sửa nguồn đã freeze của v1. A2 nhận path trong IR gốc,router,peer ID/IP,
chiều import/export,giá trị sai và danh sách ID do chính model khai báo.
Không tự chọn ID thay thế,không đổi schema/renderer/prompt/model/settings.
A1 vẫn literal FAIL. Compiler chiếu từng router nên index trong PlanError cũ
không luôn là index toàn mạng;diagnostic mới đối chiếu trực tiếp IR gốc.

5test mới đạt và8contract/controller test chạy lại trên v2 đạt. Audit14raw
output v1:giữ nguyên output,cả14vẫn bị từ chối đúng,định vị đầy đủ lỗi
cross-reference;14payloadA2 đều qua bộ đếm context thật. Hai initial payload
byte-identical với v1.4control reference/fault tái sử dụng sau kiểm hash;
không chạy lại campaign/control đã hoàn tất.

Evidence:`results/unified-v2-feedback-20261130/summary.json`;raw/payload
chẩn đoán đặt cạnh summary. Pilot riêng
`runs/unified-dev-20261130-v2-01`:6quỹ đạo,max26call,đã freeze,0call mới.
Đây là kiểm chứng chất lượng feedback,chưa là hiệu quả tự sửa của model.
B1/A1 giữ cùng phương pháp; mọi verdict và chi phí mới lưu riêng,không chọn
kết quả đẹp giữa hai phiên. Không mở rộng eval/72dev lúc này.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_v2.sh run
```

Cần mật khẩu sudo trong Terminal;startup kiểm sức khỏe trước sinh.
Dừng mềm bằng `bash ops/run_unified_dev_v2.sh stop`,kiểm tra
`bash ops/run_unified_dev_v2.sh status`;chỉ tắt máy khi safe_to_power_off=true.
Tiếp tục bằng `bash ops/run_unified_dev_v2.sh resume`. Mất điện giữ inflight
để audit,không xóa marker. Không chạy lại v1.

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

## Contract full-plan inline — 2026-12-01

Đã triển khai `unified-public-bgp-inline-v3`,không sửa v1/v2 đã khóa.
Model chọn đầy đủ ASN,peer,originate và policy trực tiếp trong từng peer.
Không còn chuỗi tham chiếu import/export ID;policy gồm rules có thứ tự và
default rõ ràng. Renderer chỉ tạo tên policy/rule xác định từ nội dung để
hạ xuống FRR;không normalize/fold rule,không tự sửa quyết định mạng.
Đây là full synthesis từ public input,không dùng parent model cũ.

Initial/repair cùng schema full-plan;B1 một call,A1 literal FAIL,A2 lỗi thật,
max5repair,modelQwen3 4B/settings/budget3072 giữ nguyên. Inline contract
luôn gắn policy rõ ràng;không biểu diễn policy unattached,không tự chuyển
unattached thành allow/deny. Đây là giới hạn công bố của phương pháp mới.

8unit tests đạt;10codeccontrols offline bao gồm saiASN,self-neighbor,thiếu
peer/origin,leak,đảoaction,receiver-blocks/sender-allows;quyết định sai được
giữ nguyên để grader bắt. Unattached control bị từ chối rõ ràng. Positive
full-plan repaircontext3950/4260tokens vừa12288;đây không đảm bảo mọi output
model vừa3072tokens,output cắt vẫn fail và được giữ.

Evidence:`results/unified-inline-preparation-20261201/summary.json`.
Run hiện hành:`runs/unified-dev-inline-20261201-02`;bản-01 chỉ prepare,0call,
được giữ với note superseded sau sửa cách nhận target ASN lồng trong
protocol_scope.allowed_protocols. Không ghi đè manifest cũ.

**Chưa có calibration native hoặc model call của phiên bản mới.** Không dùng
control v2 để tuyên bố renderer mới đạt. Chuẩn bị8control native:positive,
exportdecisionfault,wrongASN,missingpeer ×2BGPdev;chỉ khi đúng verdict và
bắt đúng target mới freeze. Runner lock/health/STOP/inflight/restore giữ như
controller cũ;calibration thất bại không mở generation.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_inline.sh calibrate
```

Cần mật khẩu sudo Terminal;không gọi model. Launcher tự freeze chỉ sau khi
8controls đạt. Sau review calibration mới dùng
`bash ops/run_unified_dev_inline.sh run` cho6quỹđạo,max26call. Không chạy lại
v1/v2. `stop`/`status`/`resume` cùng launcher;đợi safe_to_power_off=true trước
tắt máy. Mất điện giữ inflight,audit thay vì xóa marker.

## Inline v3 calibration nghiệm thu — 2026-12-01

Đã đối chiếu artifact:8/8control đạt điều kiện;2positive đều fullpass cả
syntax/scope/native/Batfish/export.6negative bắt đúng lỗi mục tiêu:wrongASN
ở scope,missingpeer ở necessaryguard;BGP01 `leak` thực chất all-export-blocked
bị guard bắt;BGP02leak được native/Batfish/sender-export cùng bắt fail.
Không gọi guardfail là full-verifier run. Restorepass,khônginflight,freeze
hash hợp lệ. Đây là tính đúng công cụ/codec,chưa là thành công của model.

Evidence:`results/unified-inline-calibrated-20261201/summary.json`.
0modelcall;pilot6quỹđạo,max26call sẵn sàng bằng
`bash ops/run_unified_dev_inline.sh run` trong Terminal sudo. Không cần chạy
lại calibration. Sau pilot kiểm rawschema/renderedsyntax/fullpass vàstagnation
riêng biệt;không mở rộng eval hoặc sửa primary. Dừng/kiểm/tiếp bằng
`stop`/`status`/`resume` cùnglauncher.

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

## Inline v4: output allowance và import location — 2026-12-05

Đã triển khai `unified-public-bgp-inline-v4` riêng. Model/digest4B,
context12288,schema,prompt,renderer,grader giữ nguyên v3. Hai delta công bố:
num_predict3072→4096 áp như nhau cho cả2ca/B1/A1/A2;A2 bổ sung path đến
rule exact-prefix đầu tiên hoặc default đang DENY import tại router/peer.
A1 vẫn literalFAIL;không đổi action giúp model,không ghi đè raw/runv3.

12unit/contract tests đạt. Đã kiểm26repairpayload từ13artifact lỗi thật,
cảA1/A2 đều vừa context thật với reserve4096,margin64;maxprompt6602.
4096là ngân sách thử mới,chưa đảm bảo mọi output hoàn tất. Hai thay đổi
cùng lượt không tách được tác động nhân quả,không kết luận tốt hơn trước
khi đo. Không thêm chỉ dẫn FRR vào prompt.

8nativecontrols v3 tái sử dụng sau đối chiếu toàn bộ source/config/evidence
hash và xác nhận cùng function schema/materialize,không chạy lạicalibration.
Run`runs/unified-dev-inline-v4-20261205-01` đãfreeze,0modelcall.
Evidence:`results/unified-inline-v4-preparation-20261205/summary.json`.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_inline_v4.sh run
```

Pilot6quỹđạo,max26call,không eval. Sudo cần mật khẩu Terminal. Có thể tốn
hơn đợtv3(103phút);không có cam kết hoàn tất dưới2giờ. Dừng ở biêncandidate
vàrestore bằng `bash ops/run_unified_dev_inline_v4.sh stop`;kiểm
`bash ops/run_unified_dev_inline_v4.sh status`,chỉ tắt khi safe_to_power_off=true.
Tiếp tục bằng `bash ops/run_unified_dev_inline_v4.sh resume`. Mất điện giữ
inflight để audit,không xóa marker. Sau pilot đo completeness/materialization,
renderedsyntax,mandatoryfullpass vàstagnation riêng;không chọn kết quả đẹp
hoặc thay scoreprimary.

## Dừng khẩn cấp inline v4 — 2026-12-05

STOP là dừng ở biên candidate; HTTP call nonstream đang dở không bị hủy
bởi fileSTOP hoặc SIGTERM(handler chỉ ghiSTOP). Không hứa stop tức thì.
Có launcher riêng `ops/emergency_stop_inline_v4.py`:sudo --abort xác minh
freeze và exactworker trong repo,giữ snapshot state trước khi SIGKILL đúng
worker,giành lablock rồi restore. Không xóa inflight/không retry generation.
Chạy `sudo runs/batfish-venv/bin/python ops/emergency_stop_inline_v4.py --abort`.
Chỉ shutdown khi output `lab_safe_to_shutdown: true`. Cờ này xác nhận
runner/lock/restore;không khẳng định campaign hoàn chỉnh. Ordinary status
có thể vẫn safe_to_power_off=false vì inflight được giữ để audit. Resume
sau ngắt khẩn cấp phải audit vòngdở,không xóa marker để sinh lại.
Script đã py_compile/check read-only;chưa thực thi abort thật do sudo cần
mật khẩu. --check bằngsudo đọc được /proc rootworker đầy đủ hơn user thường.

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

## Kiểm soát chất lượng trước thí nghiệm tiếp — 2026-12-05

Đã thêm audit độc lập `scripts/audit_unified_run.py`:kiểm hashmessages/options,
roundbudget,B1onecall,A1literalFAIL,initialparity,candidateidentity và
provenanceverdictcache;pass phải có đủ5mandatoryreports. Auditv4integritypass,
không đổi verdict;không đồng nghĩa xác nhận semantic correctness toàngrader.
Evidence:`results/unified-inline-v4-completed-20261205/integrity-audit.json`.

Phát hiện rủi ro A2BGP01round2:latestoutput trước đó invalid nhưng assistant
được dựng từ older validIR,feedbacklại thuộc invalidoutput. Module mới
`repair_evidence.py` giữ nguyên rawattempt mới nhất cho cảA1/A2,không silently
fallback. A2 không định vị lỗivalidator bằng olderIR;thiếuoriginate ưu tiên
trước lỗiroute/policy dây chuyền. Overflow phải dừng trướccall.

9test mới(6context,3audit) +12inline regression đạt.26payload từ13output
thật đều vừa context(maxprompt8121,reserve4096,margin64);payload mới có thể
vượtbudget và khi đó phải dừng,không dùng kết quảfit này như bảo đảm mọicall.
Evidence:`results/quality-audit-unified-20261205/summary.json`.0generation,
không sửa stageduserfiles/oldfrozenruns. Module mới đãtest,chưa ghép vào
runnerfreeze mới;không yêu cầu chạy lại campaignv4. Chưa kết luận hiệuquả
model được cải thiện và chưa mở7Bcampaign.

## Tích hợp hoàn chỉnh context và streaming — 2026-12-05

Đã tích hợp latest-attempt context vào runner riêngv5;kiểm resume/parity/cache/
lock toànluồng,initialpublic-only vàkhông đổi so v4. DiagnosticA2BGP02 thật
đúng1call từmodelparent đã chạy nhưng hết900giây trước response hoàn chỉnh;
giữ environment_error,không retry,tokenAPI unavailable=null. Log dịch vụ
xác nhậncancel vàallslotsidle. Không ghi thành candidatefail/modelineffective.
Nguồn:`runs/evidence-aligned-one-repair-20261205-01/summary.json`.

Để sửa tầngvận hành,đã tích hợp streaming vào runner v6,không sửa nguồn đã
freezev4/v5. Ghiactualtransportrequest,NDJSONchunks vàprogress trong khi sinh.
Không coi chunkcount làtokencount. Chỉ finalAPImetadata mới cung cấp token.
STOP kiểm sau mỗi chunk;đóngresponse khi ngắt,giữpartial vàEterminal,restore
lab;resume tiếptrajectorykhác,không retry vòng đãngắt. Vì vậy cancel có thể
thay đổi completeness/chi phí trajectory;không coi như quỹđạo không bị ngắt.
IdleHTTPtimeout60giây,totaldeadline1800giây phù hợp hơn max4096tokens ở
~3token/s;đây làdeltaorchestration công bố,không thaymodel/options.

45tests đạt;smokeNDJSON thật1call/1outputtoken đạt(transportonly,không có
định tuyến/candidate/score).8nativecontrols táidùng đúnghash(codec/grader
không đổi),v6freezeđạt. Không đòi chạy lạicalibration hoặcprimary.
Evidence:`results/evidence-aligned-integration-20261205/summary.json`.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash ops/run_unified_dev_inline_v6.sh run
```

Sudo lab cần mật khẩuTerminal. Launcher sẵn chạy trọn6trajectory,max26call;
không cần chia2call/batch. Chưa chạy campaignv6;chưa có cải thiện model được
đo. Không chạy lại v4/v5/diagnostic1call. Dừng bằng
`bash ops/run_unified_dev_inline_v6.sh stop`. Xem gọn:

```bash
runs/batfish-venv/bin/python ops/unified_status.py runs/unified-dev-inline-v6-20261205-01
```

Chờsafe_to_power_off=true sau restore;resume bằnglauncher v6. Nếu lỗi giữa
đoạn ghi state/restore vẫn giữinflight vàphải audit,không xóa marker.

## V6 review và sửa object có đối chứng — 2026-12-06

V6 hoàn tất6/6:5fail/1E,11call,9materialization,2lengthcutoff. Restorepass,
khônginflight,hash/verdict integritypass. BGP02A2 đã qua import necessaryguard
nhưng xuất hiện H2advertised=True trong native sender evidence;lab thiếu
route/reachability. BFv5 E vì networkkhôngexactconnected,không phải dịch vụ
mấtkết nối. Giữ cả E,disagreement và các lỗi lab/export;không đổi thànhpass.
Evidence:`results/unified-inline-v6-completed-20261206/summary.json`.

Audit context mới đối chiếu actualassistant text:không có olderIRfallback
ở v6. Cảnh báo heuristic cũ là falsepositive,được giữ hồ sơ nhưng giải quyết
bằng `actual-context-audit.json`;11actualtransportpayload khớp payload đã
lưu ngoài streamflag được công bố. Không sửa grader để làm đẹp số liệu.

Đã chạy hai diagnostic riêng,1call/model,từ cùng candidatev6 đã có native
errors. Cùngmessages/schema/options1536outputtoken,chỉ khácmodel;Qwen3 4B
vàQwen2.5 7B khácfamily nên không cô lập ảnh hưởng parametercount. Dùng
bộđếm templateđúngcho7B;digest pin/modelloaded/APIpromptcount kiểm đúng.
Không tải model mới.4B785outputtoken/~150giây:chọn duplicate set_originate,
lastwrite thay listtrước,dẫn tới mấtH2;syntaxP/guardF.7B548token/~120giây:
chọnexportpolicy/defaultdeny,routing chưa đạt;syntax/scope/guardP,BFE còn
coverage+routefailure. Không candidate nào đủgate offline để chuẩn bịnative
replay;không có fullpass mới,không mở thêmcampaign/LLMcall.

Cả2diagnostic không làA2standardtrajectory,không đổ vào score6hayprimary.
7Bprepare-01 lỗi thiếuVERSION trướccall(0generation),giữ tại chỗ và thay
bằng-02 sau bổ sungcontracttest;không overwrite.
Evidence:`results/observed-object-repair-pair-20261206/summary.json`.

Đã triển khai codec opt-in`bgp-inline-policy-actions-v2-atomic`:mộttrường
chỉ được thay một lần/transaction;wholepeer vàsubfield khôngghi chồng.
`set_originate` là list thay thế đầy đủ,khôngappend. Rejectduplicate cópath,
không tựunion/dedup hoặc cứu quyết định sai.6tests riêng vàcounterexample
4B thật được reject tại$.actions.5(đổi versionchỉ cho control,không sửaverdict
cũ).63regressiontests đạt. Codec mới chưa có hiệu quả model/native calibration
riêng,chưa ghép vào runv6 frozen;không tuyên bố đã sửa được routing.
Handoff tối thiểu:`results/observed-object-repair-pair-20261206/handoff.json`.
Bước tiếp phải thiết kế repairtransaction rõ semantics vàđánhgiá tác động
trên dev trước freeze;không tăngprompt/campaign vôhạn hoặc mở eval lúc này.

## 2026-12-06 — Pre/post patch admission

Đã triển khai parent/evidencehash,atomic-v2,preservationgate vàpilotpaired
control/treatment;77tests vàhistoricalreplay đạt. Chọn1parent cósenderleak
vàH1↔H3/sourceRIBpass. Chưa gọi model;2controlnative rồimax4pilotcalls
cầnTerminalsudo. [Báo cáo chính](phases/bgp-plan-study-20261120.md#bgp-patch-admission-theo-điều-kiện-trướcsau--2026-12-06),
[receipt](../results/patch-contract-study-20261206/readiness.json).

## 2026-12-06 — Pre/post pilot đã hoàn tất

Control7B:1proposal→fullpass181checks,giữ145parentpass và2chiềuH1↔H3,
H2tạinguồn nhưng0/14export. Treatment:2proposal,no-progress+cycle,giữparent.
2narrowcontrolsđạt;deny-allregression bịchặn.3callthực,restorepass,không
inflight;primarykhôngđổi. [Báo cáo chính](phases/bgp-plan-study-20261120.md#prepost-pilot-hoàn-tất--2026-12-06),
[proof](../results/patch-contract-study-20261206/completed.json).
Không rerunstudy-08;tiếptheođềxuấtfreshsynthesisdev trướcchọnphiênbản.


2026-12-06: Fresh BGP Control/atomic/pre-post runner đã kiểm offline (91 test, gồm 14 mới); pilot 2 ca/12 call chưa chạy. Xem [báo cáo](phases/bgp-plan-study-20261120.md) và `results/fresh-bgp-prepost-dev-20261206/readiness.json`.

2026-12-06 fresh BGP pilot: 12 call đều length/1536 token, 0 parent IR, network chưa chạy; 2 ca fail hết ngân sách, restore pass. Review: `results/fresh-bgp-prepost-dev-20261206/completed-review.json`. Không rerun frozen campaign.

2026-12-06 fresh v2: 5 diagnostic call có raw/hash; khắc phục truncation và prefix schema, model tự sửa ID; IR/render pass, FRR thật 18/18 pass. 98 regression tests pass. Pilot mạng 2 ca/12 call đã freeze, chưa chạy; xem báo cáo BGP và `results/fresh-bgp-prepost-dev-v2-20261206/readiness.json`.

2026-12-07 fresh v2: 3 call, 2 E, restore pass. BGP02 output-repair đạt IR nhưng atomic request bị adapter sentinel none chặn (bị gán nhầm context_blocked); BGP01 native lab đạt, 17 Batfish disagreements giữ E. Xem completed-review trong results/fresh-bgp-prepost-dev-v2-20261206.

2026-12-07: adapter global parent giữ sentinel none/IDs đã sửa opt-in; request thật4880tokens, patch1536;102testpass. Continuation BGP02 -02 đãfreeze, kế thừa2call và tối đa4call mới; sudo/lab còn chờ. Xem báo cáo BGP.

2026-12-07 continuation BGP02:1atomiccall/14actions,15targetchecks tiến triển;export28P/1F,advertisedH2 14/14pass;lab13F/BFcoverageE còn. Guardreject,parentgiữ,restorepass. Review/handoff tại results/fresh-bgp-global-continuation-20261207.

2026-12-07: root-family onecall vẫncycle (khônglab); global-policy onecall tạocandidate mới8actions,codec/render+FRR18pass,networkchưachạy.108testpass. Saved replay đãfreeze tại runs/bgp-global-policy-lab-20261207-01, launcher ops/run_bgp_global_policy_lab.sh; mọi kết quảâm giữ tại results/bgp-root-feedback-20261207.

2026-12-07 global-policy lab:export29/29pass,FRR18/18,scope20/20;lab13F/BFcoverageE còn,fullpass0.16targetprogress,guardreject,parentgiữ,restorepass. Review results/bgp-root-feedback-20261207/completed-lab-review.json.

2026-12-07 missing-IN A/B chuẩn bị:0Qwen,0/2deploy; candidateA ba614b vs parent35b5e54c,47insufficient đãphânloại;B chỉINpermit14peer,FRR18pass;6tests+partialsummarysmokeđạt. Rootlauncher ops/run_bgp_import_ab.sh, kếtquả runs/bgp-import-ab-20261207-01/summary.json. Native-only,BatfishBnot_run.

2026-12-07 A/B missing-IN xong:2deploy/0Qwen, A55P13F→B68P0F;13assertionskhôiphục,4chiềucùngprefixsent chỉhọcởB;H2sourcegiữ/14exportkhôngleak,restorepass. CLIneighbor-detailunsupported;rawrouteauditriêng có3testpass,giữtablegốc. BF Bnot_run,khôngmodelrepair/fullpass. results/bgp-import-ab-20261207/summary.json.

2026-12-07 post-AB:1call7B,19actions nhưngchỉ13INchanged;OUT/originationkhôngđổi. FRR18pass/119tests;BFoffline14OUTpolicyfail+coverageE.0native deploy,parentgiữ. Evidence/handoff results/bgp-ab-evidence-repair-20261207.

2026-12-07 obligationgate:replaycũbắt1IN/14OUT/15coverage;1proposal7B mới là13exportnoops,hashbằngparent,atomicreject. Ledgernew14IN/14OUT/15coveragecònmở;0deploy/0callthêm;131testspass. Table/evidence results/bgp-obligation-study-20261207.

2026-12-07 complete decision-table:1call7B907outputtokens,đủ6router/14peer;hạ20atomicv2literalđạt,nhưngINdenyH1H3/OUTpermitH2/origin15coveragecòn. Gateofflinechặn,0deploy,parentgiữ;135testpass,wire/token/lowering28directionauditkhớp. results/bgp-decision-table-study-20261207/completed.json.

2026-12-07 publicfactsablation:1call cùngtable/model/settings,1assistantmessagebỏbadnetworkchoices. ModelINpermitH1H3,necessaryKEEP10open→0;OUT14/coverage15vẫnmở.0deploy,parentgiữ,khôngclaimnativepass. results/bgp-table-public-facts-20261207/completed.json.

2026-12-07 stagedmodel:typedpublicpredicates chọnđúngIN/OUT;origarrayfailgiữlịch sử;singlehostsource modelchọnR1/R4/R6. Finalcandidate26e804f… quaFRR18/BF/14OUTDENY,0coveragegap;146testpass. Targetidentitybridgecalibration14BFwitnesskhớp nhưngthiếunativevẫnbịreject. One-native launcher ops/run_bgp_model_full_lab.sh đãfreeze,cầnTerminalsudo. results/bgp-staged-model-20261207/readiness.json.

2026-12-07 BGP02 stagednative fullpass:5toolsP,181recordedchecks(incl12diagnosticprobes),29targetsF→P/0regression/0insufficient,0disagreement,restoreP. Acceptedcheckpointriêng/hashverified,historical/primaryunchanged. Seen-devmethod/schemaevolved,khôngstandardA2score;nextfreeze+8devfaircomparison. results/bgp-staged-model-20261207/completed.json.


## 2026-12-07 — Fresh-choice offline preflight

Thêm contract BGP sinh mới một nguồn/host LAN, model tự chọn peer/ASN/policy;
9 contract tests đạt, 8 public structured dev payload đủ context. Xác minh
141 evidence hashes và roundtrip IR/config byte-exact của BGP02 full pass cũ.
0 model call/0 deploy mới; chưa tích hợp/freeze/chạy đối chứng mới.
Chi tiết và phần còn thiếu: [báo cáo chính](phases/bgp-plan-study-20261120.md),
[receipt](../results/fresh-choice-dev-20261207/preflight.json).


## 2026-12-07 — Fresh-choice controller đã khóa, chờ chạy lab

Nối fresh IR→atomic-v2→pre/post, A1 literal FAIL/A2 Control, accepted-parent
checkpoint, stop/status/recover. 76 unit/contract/regression tests đạt. Tái sử dụng
16 control tương thích sau kiểm233 file inventory/5719 source-evidence hashes;
0 call/deploy mới. Chuẩn bị run72trajectory/trần312call riêng. Cần Terminal sudo
để đo hiệu quả mới; không thay primary hoặc B1 raw-FRR lịch sử.
[Báo cáo/lệnh](phases/bgp-plan-study-20261120.md),
[receipt](../results/fresh-choice-dev-20261207/controller-readiness.json).


## 2026-12-08 — Chẩn đoán fresh-choice và phạm vi cam kết

Chỉ đọc, không gọi model, không chạy lab, không đổi grader/primary/hash đã khóa. Campaign `fresh-choice-dev-20261207-01` (Qwen2.5-7B, chỉ dev):
72 trajectory, 178 call, 18 pass / 54 fail / 0 environment_error; summary, state và log khớp. Chẩn đoán ở
[CHAN_DOAN_FRESH_CHOICE.md](CHAN_DOAN_FRESH_CHOICE.md): 81 vòng `codec_rejected` (77 eBGP do `Undefined policy ID`, 4 A2 OSPF/path do statement ngoài policy);
48/60 call sửa eBGP trùng `messages_sha256` (~245k token); 24/24 vòng `cycle` OSPF/path byte-identical; prompt v1 không có grammar OSPF.

Phạm vi ghi vào [YEUCAU_DOAN.md](YEUCAU_DOAN.md): Y22 tách 4096 (proposal) / 8192 (primary thực tế) / 12288 (7B dev); Y01 và Y32 nêu fresh-choice là chẩn đoán dev
7B mở rộng, không phải kết quả 4B hay bằng chứng chống tự sửa. Các thay đổi tiếp theo là file `-v2` với manifest riêng; manifest campaign đã khóa không đổi.


## 2026-12-08 — Fresh-choice v2 chuẩn bị offline (S1/S2)

Không gọi model, không chạy lab; file mới `-v2`, manifest campaign đã khóa không đổi (`run_fresh_choice_dev.py check` đạt). Guard request sửa trùng
`messages_sha256` (A1 và A2 như nhau, không phụ thuộc ngân sách), prompt `bgp-fresh-host-source-v2`, A2 nêu ID chưa định nghĩa; chuẩn bị ablation prompt
OSPF/path (`frr-system-v1` so với `v4`, chỉ khác system prompt) với manifest riêng có `commitment_scope`. Replay 77 raw eBGP: vẫn bị từ chối cùng lỗi;
guard v1 sẽ bỏ 48 call/245.184 token. 12/12 pass hybrid qua `parse_configs`. 16 test mới, 45 test fresh-choice/prompt đạt.
Chưa có kết quả model v2. [Chi tiết](TIEN_DO.md), [receipt](../results/fresh-choice-dev-v2-offline-20261208/s1-replay.json).


## 2026-12-08 — Dev treatment v2 chuẩn bị xong, chờ chạy

Chọn giả định 7B (chỉ dev, mở rộng). Nhánh treatment (OSPF/path `frr-system-v4`, eBGP `bgp-fresh-host-source-v2`, guard) trên 6 ca dev: 54 trajectory, trần 234 call,
manifest riêng có `commitment_scope`, 16 control dùng lại, 0 call/deploy. Control OSPF/path lấy từ campaign v1 đã đóng (không chạy lại). Payload treatment khác control
chỉ ở system prompt. Cần Terminal sudo để chạy; chưa có kết quả model v2. [Lệnh và phạm vi](TIEN_DO.md).
