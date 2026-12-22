# Hoàn thiện BGP và bộ nộp — kết quả thực thi18/11

Chưa sẵn sàng nộp. Mục tiêu hoàn thành cam kết không có nghĩa mọi output model bắt buộcpass; proposal cho phép kết quả âm, nhưng tool/coverage và sản phẩm cần bằng chứng đầy đủ. Phần mới dưới đây chưa đổi scoreprimary hoặc model4B mặc định.

## Đã thực hiện

- V10:2initialcalls với publicfacts gọn và grammar export mới. BGP01truncated ở3072outputtokens;BGP02syntaxfail. Không tự nối output hoặc đưa cấu hình bị cắt vào lab.
- Tải riêngQwen2.5:7b-instruct-q4_K_M vào models/ollama(ignored), pin digest`845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`. TokenizerHF revision`a09a35458c702b33eeacc393d103063234e8bc28`, hashfiles vàtemplate pin riêng. Không đổi daemon/driver/globalconfig.
- Survey2BGPdevca/1repeat: cùnginput/prompt/options với4Bcontrols, chỉtagmodel đổi trongpayload. Cả2initialfail syntax.4repairs ởcontract đầu,2compiler-branch repairs,2causal-branch repairs vẫnfail; mỗi nguồn cuối ởrepairindex4, dừng do lặpconfig. Không nội suy index5, không tính các nhánh thaypolicy thànhA2benchmark.
- Contextcompiler opt-in chỉ xếp lại câu lệnh model vào contextFRR. Mọi semanticcommand phải giữ nguyênmultiset; không thêm ASN,peer,prefix,interface hay maprule.4reference/faultcontrols offline đạt kỳ vọng. Nó không sửa lựa chọn model: self-neighbor,thiếuinterface vàprefixpolicy vẫn bị tool phát hiện. Không bậtcompiler ởpipeline mặc định.
- Tool giải thích prefix-list/route-map theo tập con hẹp: trace chỉ từcandidate vàpublicfacts. Unsupported trảunavailable; không thaygrader hoặc tạo cấu hình. Unit tests phân biệtprefix-listdeny vớiroute-mapdeny vàcatch-allpermit.
- README đã rút gọn; ops/README.md phân biệt lệnh hiện tại vàhistory. Báo cáo8trang/slides10trang đã xuất lại; demoStatic/BGP cũ replayexit0. Stagedindex giữ nguyên.

## Bằng chứng và chi phí

[Summary/hash/metrics theo nhánh](../../results/bgp-completion-work-20261118/summary.json).12candidatecalls thật+1preflightcall: candidate75660input/23336outputtokens,3754.29giâyLLM; preflight19input/3output,32.93giây ghi riêng. Đây là chi phí cả đợt diagnostic, không phải mean mỗi intent của một benchmark chuẩn.

Máy đo thực:RAM23GiB,GPU RTX2050/4096MiB; snapshotloadedmodel5583719627bytes,size_vram2764224593bytes,context12288. Đây là snapshot trongpreflight, không phảipeakRAM/VRAM. API/tokenizer count khớp ởpreflight vàmọi candidatecall; template/context không cắtâmthầm. Deadline7B1800giây so với4Bcontrol900;2initial7Bđều trả dưới900, nhưng có warmup7B riêng nên không suy causal speedup.

175coretests+17opstests đạt. Source-onlypackage, validator vàCLI được kiểm riêng; không thay fresh-hostlab. Báo cáo chính giữ nguyên216VN/288structured và72task-aware45P/23F/4E.

Nguồn ngữ nghĩa tool: [FRR route maps](https://docs.frrouting.org/en/latest/routemap.html), [prefix filtering](https://docs.frrouting.org/en/latest/filter.html). Modelsource:[OllamaQwen2.5tags](https://ollama.com/library/qwen2.5/tags); digest thực tế lấy từ service vàpin trướcgeneration.

## Lab cần chạy trong Terminal riêng

Đã prepare/check19entry, chia hai stage:

1.9entrysemantic:4controlđúng/lỗi gieo,3configuration chẩn đoán(originationcounterfactual),2outputv10. Outputtruncated giữfail trước lab, không áp dụng. Counterfactual không làmodel success.
2.10entrycompiler:4controlqua transform,4savedmodeltransforms,2endpoint mới theo thứ tự sinh; không chọnbest-of. Giữrawfail khácpipeline status. Control phải đạt trướcendpoint mới. Dùnghealth --query dướiparentlock, đã sửa nested-lockbug.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo bash ops/run_bgp_final_checks.sh
```

Kiểm tra trước không cần sudo:`bash ops/run_bgp_final_checks.sh --check`. Mỗi stage dùngoutputmớiđãkhóa, giữrunlỗi cũ. Không chạy lại khi córeplay; nếu stage1chặn thì stage2chưa chạy. Output:
`runs/bgp-semantic-calibration-20261118/replay/summary.json` và
`runs/bgp-compiler-lab-20261118/replay/summary.json`.

Đây là kiểm chứng, không sinh model hoặc bảo đảmmodelpass. Workflow exit0 chỉ nói đã thực hiện hết; cần đọccontrolassertion/modelstatus/disagreements/restore riêng. Phiênagent không có mật khẩu sudo nên chưa thể tự nghiệm thu lab.

## Sáu đầu việc còn lại

| Đầu việc | Đã có | Còn thiếu |
|---|---|---|
|Calibration eBGP/verifier|Reference/fault thật và2bất đồngBGP01 tái hiện;2plan mới đãkhóa|19entrylab; kết luận origination/adapter theo dữ liệu, chưa sửagrader|
|Surveydev|VI–EN4cặp+lab;7B2ca vớihardware/token/time vàkết quả âm|Chưa generalize7B ra8ca hoặc chốt modelmới|
|Dev/demo|3staticcandidate fullpass;demoV1static/BGP cũ đủproof|Nếu chọncompiler/recipe mới, cần8dev/3repeat/cùnginitial giữaB1/A1/A2|
|Freeze/eval|Primarygốc và85endpointre-evaluation giữ riêng|Chưa chọn/freeze phiên bản mới, chưa reevaluate24ca đã xem;228repairchưa sinh không nội suy|
|Metric|Primary/dev metrics vàCIcase-cluster;thêm chi phísurveyđợt này|Metric mới chỉ saucampaign mới thực sựchạy|
|Bộ nộp/repo|README/bảng nghiệm thu/report8trang/slides10trang/demo nguồn|Fresh-hostlab,reviewbộ nộp/video hoặc demo trực tiếp;commit/push chưa thực hiện|

Sau lab mới quyết định giữcompiler hay loại nhưmộtthử nghiệm âm, rồi khóa phiên bản. Không coi triển khai prototype hoặc thêmtest là đã hoàn thành đồ án.
