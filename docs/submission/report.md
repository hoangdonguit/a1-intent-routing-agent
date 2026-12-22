# A1: Sinh cấu hình định tuyến từ intent có kiểm chứng tự động

## 1. Bài toán, nguồn yêu cầu và phạm vi

NT539.R11, Nhóm 12: Hoàng Xuân Đồng (23520297), Nguyễn Trường Huy (23520639).
Bản thảo kỹ thuật ngày16/11/2026; chưa nghiệm thu cuối. Nguồn cam kết là
Group12_Proposal.pdf đã nộp,3 trang, SHA256
28cb9b5b018abad999c8775e1b3a1a357fea70cad08e9b3658bd46dcd5cf73a4.
Đề NT539.R11_DeTai_CuoiKy.pdf mụcA1 yêu cầu sinh–kiểm chứng–sửa từ ngôn ngữ tự
nhiên, baseline LLM một lần, đo intent/syntax/repairs/token/time.

Mục tiêu là cấu hình IPv4 FRRouting cho static, OSPF, eBGP và chính sách prefix,
ràng buộc đường đi và bảo toàn kết nối cũ. Không coi lọc prefix là firewall;
VLAN/ACL packet-filter ngoài phạm vi đã chốt. Intent đầu vào nêu nguồn, đích,
đường đi, giao thức/policy, kết nối phải giữ; topology và cấu hình nền là dữ liệu
công khai. Đầu ra gồm cấu hình mỗi router, trạng thái và evidence từng vòng.

Proposal không hứa agent luôn hơn baseline. Kết quả âm là một kết quả nghiên
cứu hợp lệ, nhưng không thay cho tính năng hoặc sản phẩm chưa nghiệm thu.
SyNET là baseline ngoài bắt buộc trong PDF; khảo sát vài cặp Việt–Anh dev cũng
được cam kết. Model6–8B và đánh giá đầy đủ LLM thứ hai là mở rộng. Bản DOCX đuôi
kép khác nội dung không thay nguồn PDF nộp. Bảng nghiệm thu chi tiết và hash
tài liệu nằm tại docs/acceptance/README.md và results/acceptance-20261114/.

## 2. Thiết kế hệ thống và bảo vệ thực nghiệm

Luồng chính: intent + topology + base → Qwen local → đầy đủ cấu hình router →
kiểm JSON/giới hạn lệnh → FRR parser và daemon load → reset lab riêng → chờ
hội tụ → Batfish/lab → phản hồi → sửa. Lần đầu repair_index=0, tối đa5lần sửa,
tổng tối đa6lần sinh. Hai agent là hai quỹ đạo riêng, dừng sớm khi đủ pass;
mốc1/3/5 trích trong cùng quỹ đạo, không là ba mẫu độc lập.

B1 dùng đúng input, model, prompt sinh ban đầu và settings của agent, chỉ sinh
một lần. Evaluator vẫn chấm offline nhưng không trả lỗi cho B1 sinh lại.
A1 nhận PASS/FAIL; A2 nhận lỗi có cấu trúc gồm thiết bị, thuộc tính, kỳ vọng,
quan sát và evidence. Không chèn đáp án từ oracle/reference vào model request.
Context guard đếm đủ template bằng tokenizer đã pin, chừa output và margin;
quá context trở thành environment error trước gọi model, không cắt input lén.

Syntax checker dùng image FRR10.7.1 đã khóa, vtysh parser và nạp daemon thật.
Chỉ cấu hình qua syntax gate mới được nạp lab. Ba-router và sáu-router chạy
tuần tự. Reset kiểm IDs container mới, tài nguyên ngoài lab và route host.
Route khác thứ tự được so multiset; metric/linkdown thay đổi thật vẫn chặn.
Lab kiểm RIB, session, prefix, ping và bằng chứng đường đi gói; ping thành công
không thay path constraint. ECMP chưa phủ hết phải công bố unsupported.

## 3. Dữ liệu, môi trường và các nhánh đối chứng

Benchmark32 ca gồm 8 dev và24 evaluation, chia đều4 nhóm static, OSPF, eBGP/prefix,
path/regression: mỗi nhóm2 dev+6eval. Public input, oracle và reference config
được tách riêng; oracle/reference độc lập với LLM. Dev dùng calibration và chọn
prompt; eval24 ca đã xem không còn là holdout mới cho những thay đổi sau đó.

Hai mode báo cáo riêng: structured synthesis chung bốn nhánh B0/B1/A1/A2,
và tiếng Việt đầu cuối chỉ ba nhánh Qwen. Structured không phải khảo sát intent
tiếng Anh. Mỗi ca/phương pháp3 repeat từ lab sạch. Giữ mọi repeat cùng ca khi
bootstrap. Raw run và continuation nối theo record path, không glob một thư
mục rồi bỏ sót các record từ run gốc hoặc đếm thêm preflight.

Pilot dùng Qwen3 4B instruct2507 Q4_K_M, Ollama0.40.16; primary context 8192,
output budget 2048. Proposal ghi4096 là hướng pilot ban đầu; manifest primary
lưu thay đổi thực tế và context API xác nhận. Máy i5-11400H, RAM24GB,
RTX2050 VRAM4GB theo inventory đã ghi trong docs/environment.md; quan sát cũ
không chứng minh trạng thái máy hiện tại. Pin model/tool/settings ở configs/.

B0 chạy SyNET gốc commit8d5c424ef4395cf6003b7a1846c03a16fd6bdc20 trong
container Z3 cô lập. Adapter không dùng template/reference để tự giải thay.
Coverage khóa 12/24 ca static/path;36 trial OSPF/eBGP unsupported, không tính
thành fail LLM. Token B0 là không áp dụng, solver/adapter/verifier đo riêng.

## 4. Kết quả Vietnamese primary

216 lượt duy nhất đã kết thúc:35 pass,178 fail,3environment_error. B1 có 11 pass,
61 fail/72; A1 có 12 pass,59 fail,1 error/72; A2 có 12 pass,58 fail,2 error/72.
Theo nhóm54 trial: static9 pass/43 fail/2 error; OSPF8 pass/46 fail;
eBGP0 pass/54 fail; path18 pass/35 fail/1 error. Không gộp nhóm hay repeat thành
các bài toán độc lập để phóng đại cỡ mẫu.

Không có quỹ đạo fail→repair→full pass trong primary. Mọi trial pass đạt ngay
vòng0. Mean repairs trên 72 trial: B1=0, A1=4.125, A2≈4.139; riêng trial thành
công đều0. Các bản ghi token thật: input B1=94098,A1=723834,A2=956137;
output B1=55567,A1=279630,A2=270180. Mean total seconds/intent lần lượt
52.23,286.87,338.87. Agent phát sinh chi phí lớn hơn khi lỗi không được sửa.

Bootstrap paired, phân tầng nhóm,10.000mẫu theo ca giữ cả 3 repeat/phương pháp:
A1−B1 vàA2−B1 cùng+1.3889điểm%,CI95%[0;4.1667]; A2−A1=0. CI chứa0 không
chứng minh tương đương. Ba error là reset isolation với thay đổi route Wi-Fi
thật; không đổi thành fail hoặc bỏ khỏi mẫu số chính. Raw811 generation records
được giữ; không output length stop trong campaign primary này.

Nguồn: results/official-vietnamese-20261114/{summary.json,trials.csv}; báo cáo
docs/phases/official-vietnamese-evaluation-20261114.md. Metric bổ sung đọc raw
tại results/acceptance-20261114/vietnamese-metrics/, không thay nhãn primary.

## 5. Structured, hồi quy và giới hạn thống kê

Structured primary có 288 trial:27 pass,140 fail,85environment_error,
36unsupported. B0=18 pass/36unsupported/18 error; B1=3 pass/51 fail/18 error;
A1=3 pass/51 fail/18 error; A2=3 pass/38 fail/31 error. B0 chỉ so trên phần chung
coverage đã khóa, không kết luận SyNET hiểu tiếng Việt. Kết quả có hạ tầng lỗi
không đủ để suy ưu thế tổng quát của phương pháp nào.

Ngày16/11 đã re-evaluate toàn bộ85 candidate endpoint lỗi trong output riêng:
76service endpoints có27pass/48fail/1error,9nonservice có0pass/3fail/6error.
Chỉ query Batfish mới, dùng archived syntax/lab đúng cấu hình và hash; không gọi
model/solver hoặc chạy lab mới. Primary vẫn giữ85error, không thay nhãn cũ.
7parser errors còn lại gồm3slash32next-hop và4no bgp deterministic-med.
195repair chưa sinh thuộc nhóm76 và33thuộc nhóm9 vẫn chưa sinh; không nội suy
trajectory đã hết5repair hay bù token/time. Đây là endpoint sensitivity,
không phải85trial mới hoặc full resumed agents.

Metric hồi quy có mẫu số18 trial path/phương pháp. VN: B1 preserved lab18/18,
A1=17/18 với 1unavailable, A2=18/18. Full intent đồng thời regression pass6/18
cho mỗi nhánh. Structured: ba Qwen đều15preserved/3breakage trên 18 trial;
intent full pass trên nhóm path bằng 0 do kết quả tổng cuối và lỗi khác.
Đây là lab regression evidence, không tuyên bố BF đã đồng ý khi service chết.

Syntax đầu/cuối, unavailable, chi phí thực đo theo mốc1/3/5 và mean repairs
được lưu trong report_acceptance_metrics.py output theo mode/nhóm. Mốc sau
khi dừng môi trường ghi unavailable, không giả0 token hay giả đã sửa đủ 5lần.
Phân tích paired structured primary nằm trong paired-bootstrap.json với mẫu
số scoreable/coverage công khai; không trộn với fixed-denominator VN primary.

## 6. Chẩn đoán eBGP và sửa verifier

Dev remediation có 48 call và26saved-candidate replays:6 pass/18 fail/2 error,
không là26 case độc lập. Reference8/8 và lỗi gieo8/8 được bắt. V1/v4 mỗi nhánh
chỉ3/8terminal full pass; OSPF cải thiện với v4 nhưng static/path giảm, vì vậy
không đổi prompt mặc định chỉ theo những ca đẹp. Output BGP có cắt2048;
cap 3072 tạo đủ JSON nhưng repair context cần8333>8192. Context12288 đã chạy
thật, chưa đem lại full BGP pass.

BGP01/context 12288: lab14 Established nhưng14 Policy/0 received prefixes,
thiếu import/export thực tế; Batfish báo pass,17 property bất đồng. BGP02 có
10 Established/4Active,14 Policy/0 received và5 property bất đồng dù hai report
cùngfail. Bộ gộp giữ environment_error, không chọn kết quả có lợi.

Calibration mới dùng hai dev ×6variants: reference, thiếu import, thiếu export,
thiếu cả hai, sai remote-AS, lỗi prefix. FRR thật chấp nhận syntax12/12;
Batfish cũ báo pass cho3variant thiếu policy của BGP01 và thiếu import BGP02.
Đây là bằng chứng trực tiếp model coverage không ngang FRR traditional policy.

Guardv2 ban đầu trả environment_error khi thiếu policy. Sau12 controls lab thật,
adapter frr-cumulus-default-policy-v3 biểu diễn implicit directional deny trong
snapshot, không sửa candidate.12/12 controls khớp lab,0 property disagreement;
restore2/2exit0. Peer-group/VRF/alternate filters/default khác vẫn unsupported.
Regrade đầy đủ 8 reference+8 fault+26 candidate dev: controls đều đạt; candidate
6 pass/20 fail/0 env. Hai BGP chuyển error→fail trong run mới, lịch sử6/18/2giữ
nguyên. V3 không cứu cấu hình sai thành pass; chỉ sửa lớp mô hình của verifier.

Calibration18/11: thêm1transitnetwork tạiR2 tái hiện2bấtđồng; bỏnonconnected
origination khỏicandidate làm hếtbấtđồng nhưng vẫnfail. V5 guardgiới hạncoverage
cho nonconnectedorigination, giữquery/failedchecks vàbấtđồng; không sửa route.
Re-evaluate14savedconfigs với exactlabhash:8controlsstable,2F→E vìcoverage,
khôngpassmới;19labverdictgốc giữ nguyên. Impactscan218VN/108structuredBGPround:
117VN cópattern nhưng0đãtớiBatfish; structured0. Không đổi primary.

## 7. Khả năng tái lập, khảo sát và demo

README dẫn đến lệnh tái lập, troubleshooting và bảng nghiệm thu. Raw runs/model
weights ngoàiGit; giữ manifest/hash và stagedindex, không xóa hồ sơ lỗi. Source-only
package gần nhất đạt177unit/contracttests, validator32ca vàCLI. Đây không thay
nghiệm thu lab từ máy mới; rawruns cần bảo quản để replay đầy đủ.

Khảo sát VI–EN:4cặp cùng nghĩa trêndev, mỗi nhóm1ca,1repeat; cùngmodel/options,
chỉ thay intent.8calls dùng VI6043input/2785outputtokens, EN5984/2951.
Replay đầy đủ:VI=1P/3F/0E,EN=1P/3F/0E; path/regressionpass cảhai.
Static sai next-hop,OSPF sai grammar,BGP thiếu policy/self-neighbor. Không suy
hai ngôn ngữ tương đương từ4cặp. Nguồn:results/language-lab-20261117/summary.json.

Devv1:72lượt,208calls;B1=9P/15F,A1=9P/15F,A2=12P/10F/2E,trên24lượt/nhánh.
A2Static01 failr0→fullpassr1 ở3repeat của cùng1ca; raw/config/feedback khớp.
A2 sửa3/15initialfail. Mean repairs B1/A1/A2=0/3.125/2.542;
mean total seconds=58.07/299.69/333.07. Bootstrap10000mẫu theo8ca:
A2−B1=+12.5điểm%,CI95%[0;25], không chứng minh ưu thế tổng quát.
Devv4:30P/33F/9E; OSPF18/18 nhưng static/path giảm.9E là HTTP300timeout;
3probe900giây có response nhưng vẫnfail. Giữ riêng mọi version.

Batch task-aware18/11:72/72lượt,145calls,45P/23F/4E. B1/A1/A2 cùng15/24pass;
OSPF/path mỗi nhóm18/18, static9/18, BGP0/18. Không có self-repair fullpass.
1E doWi-Fi route đổi lúcreset;3E BGP01 có2bất đồng.494603input/170109outputtokens,
LLM24738.38giây; trajectorytotal28248.70giây, chưa gồm startup/pretrialhealth.
Chênh lệch với v4 có nhiều yếu tố thay đổi, không gán hiệu quả riêng prompt.

Diagnostic static endpointview:3modelcandidate/2ca đều fullpass qua syntax,
scope,Batfish vàlab; gồm1lần sửa từ outputlỗi thật.4reference/faultcontrols đạt.
Chỉ đổi publicgraph choinitial, giữmodel/options/systemprompt. Repair cũng đổi
biểu diễn publicinput nên chưa làA2trajectory khóa. Không ghép vào benchmark72.
Proof/hash:results/routing-remediation-completed-20261118/audit.json.

BGP01v9/contextfeedback từng self-repair→fullpass trong devdiagnostic riêng,
2calls:11163input/4244outputtokens,795.55giâyHTTP. BGP02 đủ5repairs vẫnleakH2;
6calls:38737input/11068output,2235.28giâyHTTP,scope thay từr3. Candidate-facts
vàliteral-edit probes18/11 vẫnfail; không tính các bản sửa thủ công là model.
BGP01candidate task-aware tái hiện2bất đồng cùng lỗi prefix đồng thuận.
Survey7B:2BGPinitialsyntaxfail; các nhánh sửa vẫnfail, dừng ởindex4 khi lặpconfig.
Model/tokenizer/digest pin riêng;countAPI/local khớp; không là xếp hạng model8ca.
Compilercontext opt-in giữliteralcommandmultiset,4controls offline đạt;
19entrylab hoàn tất,8control đúng kỳ vọng,model vẫnfail. Raw/pipeline tách riêng.177core+18ops tests đạt.
Demo làreplay thật;fresh-hostlab vàfreeze/đối chứng mới chưa hoàn tất.

## 8. Kết luận, công việc còn thiếu và tài liệu tham khảo

Hệ thống đã triển khai pipeline, benchmark và các đối chứng thật; kết quả
primary không cho thấy khả năng tự sửa thành công, trong khi chi phí tăng.
Lỗi cú pháp, execution-policy, định tuyến/path, output/context và coverage BGP
là các lớp khác nhau. Tăng context không sửa được semantics; bỏ assertion
để lấy pass làm mất ý nghĩa thực nghiệm. Không hứa hiệu quả dương chưa đo được.

Calibrationv3 đã đạt12controls;8reference/8fault dev đạt sau tái chấm.
Devv1 vàdiagnostic đã chứng minh repair static; batch task-aware45/72pass
nhưng chưa tăng success giữaB1/A1/A2; BGP generation/semantics còn mở.
Đã phục hồi85endpoint và bổ sung B0/B1 sensitivity phần chung12/24ca:
B0=36/36pass, B1=6pass/30fail, delta−83.33điểm%,CI[−100;−58.33].
Ghép static primary không đổi với path re-evaluation; không áp cho agent còn
repair chưa sinh hoặc coi là dữ liệu độc lập mới. Chưa đổi primary.
Tiếp theo cần sửa BGP trên dev, giữ parsercoverage/error, review bộ nộp và
fresh-host demo. Nếu chạy lại24eval đã xem phải công bố re-evaluation/version
và giữ mọi kết quả, không best-of.

Nghiệm thu từng yêu cầu ở docs/acceptance/README.md. Model6–8B/LLM thứ hai,
UI và fine-tuning không chặn phạm vi bắt buộc theo PDF đã nộp. Chưa ghi sẵn
sàng nộp khi còn thiếu fresh-host lab acceptance và review demo trực tiếp.

Tài liệu: [1] NT539.R11, đề cuối kỳ, tr.1–2, mụcA1 và rubric.
[2] Nhóm 12, Group12_Proposal.pdf, bản đã nộp,3 trang, hash tại trang1báo cáo.
[3] Wang và cộng sự, NetConfEval, CoNEXT2024, DOI10.1145/3656296 (theo proposal).
[4] El-Hassany và cộng sự, Network-wide Configuration Synthesis, CAV2017;
SyNET gốc https://github.com/nsg-ethz/synet, commit pin ở trang3.
[5] Manifest/configs/source hashes, raw trial paths và aggregate JSON trong repo.
Không dùng các trích dẫn này để khẳng định tính năng chưa calibration trên máy.
