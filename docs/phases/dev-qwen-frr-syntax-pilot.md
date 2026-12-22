# Thí nghiệm hướng dẫn cú pháp FRR — kết quả 2026-11-11

**Hai nhánh mới đã hoàn tất đủ bốn trajectory, 24 generation; không output bị
cắt. Cả bốn fail sau 5 repair, không candidate nào vượt syntax gate đầy đủ,
không tới Batfish/lab intent. Hai nhánh đều restore thành công.** Không chạy lại
hoặc ghi đè output khi đọc kết quả.

Đối chiếu đầy đủ record/raw/request/candidate, command lỗi, settings và restore:
[comparison.json](../../runs/dev-qwen-frr-syntax-review-20261111-01/comparison.json).
So sánh chính là control mới và treatment mới dưới đây; output-budget 2048 cũ chỉ
làm đối chiếu lịch sử.

## Kết quả BGP01/BGP02 × v1/v2

Syntax pass ở đây là **toàn bộ syntax_checker pass trên đủ sáu router**, gồm
vtysh_parser và daemon_load. Không đánh đồng parser pass với vượt gate. Round
đánh số từ 0, `—` không có vòng đạt; NR = chưa được chấm, không phải pass/fail.
Tất cả có generation_calls=6, repair_count=5, stop_reason=repair_budget_exhausted.

| Ca | Prompt | Syntax pass / calls | length / calls | Vòng đầu syntax pass | Batfish / lab | Cuối | Artifact |
|---|---|---|---|---|---|---|---|
| dev_ebgp_prefix_01 | v1 | 0/6 | 0/6 | — | NR / NR | fail | [summary](../../runs/dev-qwen-frr-syntax-control-01/dev_ebgp_prefix_01-A1-0/summary.json) |
| dev_ebgp_prefix_02 | v1 | 0/6 | 0/6 | — | NR / NR | fail | [summary](../../runs/dev-qwen-frr-syntax-control-01/dev_ebgp_prefix_02-A1-0/summary.json) |
| dev_ebgp_prefix_01 | v2 | 0/6 | 0/6 | — | NR / NR | fail | [summary](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_01-A1-0/summary.json) |
| dev_ebgp_prefix_02 | v2 | 0/6 | 0/6 | — | NR / NR | fail | [summary](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/summary.json) |

**Tiến triển hẹp:** BGP02/v2 có vtysh_parser pass trên đủ sáu router ở **5/6 vòng**,
bắt đầu r1; r1–r5 vẫn daemon_load fail. Ba trajectory còn lại parser pass 0/6.
Vì vậy không báo BGP02/v2 là syntax pass 5/6 hay đã được xác minh intent.

| Ca | Prompt | Input tokens | Output tokens | LLM API (s) | Verifier (s) | Tổng trial (s) | Output khác nhau / 6 |
|---|---|---:|---:|---:|---:|---:|---:|
| dev_ebgp_prefix_01 | v1 | 20604 | 11749 | 1131.33 | 4.43 | 1136.44 | 1 |
| dev_ebgp_prefix_02 | v1 | 20531 | 11647 | 1111.68 | 4.46 | 1116.82 | 1 |
| dev_ebgp_prefix_01 | v2 | 19505 | 9271 | 821.56 | 4.60 | 826.84 | 1 |
| dev_ebgp_prefix_02 | v2 | 20369 | 10255 | 975.85 | 34.69 | 1011.61 | 2 |

Cộng dồn cả sáu vòng/trajectory; tổng trial dùng trial_total_seconds, chưa gồm
restore cuối nhánh. Cả bốn trajectory lặp nguyên output từ r1 đến r5. Hai control
và treatment BGP01 lặp nguyên output cả r0–r5 (token output có thể lệch 1 dù text
giống byte); BGP02/v2 chỉ đổi output một lần ở r1 rồi lặp đến hết budget.

## Prompt, settings, context và độ hoàn tất

- Đủ results/manifest/restore, summary và request/raw/record/candidate cho 24 vòng;
  không có lượt bị dừng thiếu artifact. Mọi raw đều done=true, reason=stop,
  JSON parse đầy đủ, sáu config khớp text materialize.
- Control dùng frr-system-v1, hash
  `761babde30e5a758987c5f7421d094e00abebc3aec624079b01a14d2cba781dc`.
  Treatment dùng frr-system-v2-ebgp-syntax, hash
  `f8149a79dff4fca92266bb28aaa70af8b41f1c299649621e6249e814bfaa7832`.
  Đã kiểm system message ở cả initial và mọi repair đúng file/hash, không chỉ
  tin manifest. Cả hai manifest chứa cùng catalog hai prompt.
- Hai manifest giống nhau sau chuẩn hóa prompt_selection/prompt_hash: model và
  digest, input/source/evaluator hash, sampling/seed, context 8192, cap 2048,
  reserve, thứ tự BGP01→BGP02, repeat 1, 5 repair và reference/fault evidence
  đều khớp. Settings.prompt_version legacy không dùng để suy prompt hiệu lực.
- Loaded-model snapshots của 24 vòng đúng digest; 20 repair feedback đều đúng
  literal FAIL. Context thực 8192; prompt count API khớp tokenizer, within_budget
  true và reserve 2048 ở 24/24 record. Headroom thực tối thiểu 2244 token.
- Initial payload giữa hai nhánh chỉ khác system message; ở repair, assistant
  history khác do candidate khác, còn initial public input/options/A1 FAIL giữ
  nguyên. Không giả rằng các repair là cùng input độc lập.

## Command biến mất, còn lặp và lỗi mới/lộ ra

### Control v1 mới

Cả hai ca, r0–r5 đều bị vtysh_parser exit 2 trên sáu router. Các lệnh lỗi lặp:
`no bgp ebgp-requires-ibgp`, `neighbor <peer> ebgp-multipath` và
`neighbor <peer> ebgp-requires-ibgp`. Evidence đầu:
[control BGP01 r0](../../runs/dev-qwen-frr-syntax-control-01/dev_ebgp_prefix_01-A1-0/round-0/evaluation/result.json),
[control BGP02 r0](../../runs/dev-qwen-frr-syntax-control-01/dev_ebgp_prefix_02-A1-0/round-0/evaluation/result.json).
Đối chiếu lịch sử: raw assistant text của control mới giống byte với output-budget
2048 cũ ở đủ 6/6 vòng mỗi ca. Đây là kiểm lịch sử, không thay hai nhánh so sánh mới.

### BGP01 v2: đổi dạng lỗi, không sửa được syntax

Các dạng neighbor `ebgp-multipath` / `ebgp-requires-ibgp` của control không còn,
nhưng không thể nói cả họ lỗi đã biến mất:

- `no bgp ebgp-requires-ibgp` vẫn lặp r0–r5.
- Mới so với control này: `no bgp ebgp-requires-external`, `no bgp ebgp-restart`
  trong router bgp, và `no ebgp-multipath` trong AF IPv4; cả bốn command bị FRR
  từ chối. Chúng xuất hiện từ r0 và lặp cả sáu vòng.
- Prompt nói không emit các keyword này, nhưng model đã sinh dạng phủ định
  `no ...`; phủ định command không tồn tại vẫn không hợp lệ. Khả năng mô hình
  nhắc lại từ cấm là giả thuyết về cách diễn đạt, chưa được chứng minh nhân quả
  bằng một repeat. Không tự sửa prompt v3 hoặc nới execution policy ở bước này.

[FRR syntax BGP01/v2 r0](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_01-A1-0/round-0/evaluation/syntax/syntax-result.json)
ghi exit 2/Unknown command; không có candidate deploy lên lab.

### BGP02 v2: gỡ lỗi parser từ r1, lộ self-neighbor lúc load

- R0 vẫn có ba dòng `no bgp ebgp-requires-external`,
  `no bgp ebgp-requires-ibgp`, `no bgp ebgp-restart` bị vtysh_parser từ chối.
  Dạng neighbor multipath/ibgp của control đã không còn.
- R1 bỏ ba dòng trên; cả sáu router parser pass, các command sai đã nêu không
  còn bị báo Unknown command. Tuy nhiên daemon_load exit 13 trên R1/R2/R4/R5/R6
  với `% Can not configure the local system as neighbor`; R3 load pass.
- Ví dụ R1 khai neighbor 10.6.6.2 trùng IP local eth2; R2 khai neighbor 10.6.7.1
  trùng IP local. Self-neighbor **đã có trong candidate r0**, chỉ lộ ở daemon load
  sau khi gỡ lỗi parser; không gọi đây là lỗi mới do repair r1 tạo ra.
- R1–r5 config giống byte, self-neighbor không được sửa. Evaluator giữ candidate
  fail ở syntax/daemon_load, không deploy lab; đây không phải environment_error
  hoặc lỗi reset. BGP/prefix/traffic semantic checks chưa chạy nên chưa kết luận.

Evidence: [r0 candidate](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/round-0/candidate/R1.conf),
[r1 candidate](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/round-1/candidate/R1.conf),
[r1 daemon load](../../runs/dev-qwen-frr-syntax-treatment-01/dev_ebgp_prefix_02-A1-0/round-1/evaluation/syntax/syntax-result.json).

## Chi phí, restore và kết luận

BGP01/v2 output giảm 21,1%, trial wall giảm 27,2% so với control mới, nhưng vẫn
fail parser. BGP02/v2 output giảm 12,0%, trial wall giảm 9,4%; verifier tăng từ
4,46 lên 34,69 s vì đi tới isolated daemon load, **không phải** thời gian chấm
lab/Batfish. Một repeat, response khác và thứ tự control→treatment cố định không
cho phép kết luận tiết kiệm chi phí tổng quát do prompt.

Hai restore.json đều dẫn tới Session triangle3 static base status=pass,
source_files_unchanged=true; Session six-destroy của mỗi console cũng pass.
Đây là xác nhận lifecycle, không thay intent verification chưa thực thi.
[Restore v1](../../runs/dev-qwen-frr-syntax-control-01/restore.json),
[restore v2](../../runs/dev-qwen-frr-syntax-treatment-01/restore.json).
Không thiếu kết quả hoặc có operational stop mới; điểm chặn đầu tiên là lỗi
candidate, sau đó hết budget sửa như đã ghi.

**Chưa nên giữ nguyên v2 làm prompt ưu tiên cho lần xác minh tiếp theo.** V2 có
tiến triển parser ở một ca, nhưng full syntax vẫn 0/12, không ca nào tới intent
check; BGP01 còn sinh thêm dạng phủ định của keyword cấm. Giữ v2 và mọi artifact
làm đối chứng, tiếp tục điều tra cách diễn đạt phủ định và mapping peer/local IP
trước khi chọn một thay đổi tiếp theo; chưa sửa hay chạy thêm gì. Một repeat
mỗi ca chỉ cho nhận định thăm dò, không chứng minh v2 kém/tốt tổng quát.

Đã cập nhật progress; giữ nguyên raw runs, prompt, execution policy, oracle và
Git index. Không chạy lại/ghi đè output/evaluation/commit/push; diff check đạt.

## Chuẩn bị đã hoàn thành (lịch sử)

## Bằng chứng chọn nội dung

Hai artifact output-budget 2048/3072 có 24 candidate parse được JSON nhưng tất cả
fail tại FRR vtysh_parser, exit 2. Trích nguyên văn stderr theo router/round tại
[historical-rejections.json](../../runs/dev-qwen-frr-syntax-preparation-20261111-01/historical-rejections.json).
Các họ command sai gồm `no bgp ebgp-requires-ibgp`, neighbor `ebgp-multipath` /
`ebgp-requires-ibgp`; ở nhánh 3072 còn có `no bgp ebgp-requires-external`,
`no bgp ebgp-restart` và neighbor `ebgp-restart`. Không lấy kết quả cũ làm control
chính cho prompt mới; chúng chỉ xác định lỗi đã quan sát và mốc lịch sử.

## Prompt mới và cách xác minh

Giữ nguyên byte-exact `prompts/frr-system-v1.txt` và `prompts/manifest.json` cũ.
`prompts/frr-system-v2-ebgp-syntax.txt` bắt đầu bằng toàn bộ v1 rồi nối đúng khối:

```text
FRR 10.7.1 eBGP syntax guidance:
- Do not emit ebgp-multipath, ebgp-requires-ibgp, ebgp-requires-external, or ebgp-restart as bgp or neighbor command keywords. Do not invent ebgp-* variants.
- Multipath uses maximum-paths <N> under address-family ipv4 unicast, only when requested. neighbor <peer> ebgp-multihop <hops> belongs under router bgp and controls TTL, not multipath.
- The eBGP policy-check knob is [no] bgp ebgp-requires-policy under router bgp; do not replace policy with ibgp, external, or restart. Do not add unrelated BGP features.
```

Khối không có địa chỉ, ASN, node/case dev, reference config, oracle hoặc lời giải.
Không thêm hướng dẫn giải topology, quảng bá prefix, activation hoặc filter cho
một ca cụ thể. “Only when requested” tránh tự áp multipath cho ca không yêu cầu;
không yêu cầu vô hiệu policy check bằng cách đưa cấu hình mẫu cần sao chép.

Đã xác minh **trên image FRR pin thực tế**, thay vì dựa vào tài liệu latest:
`quay.io/frrouting/frr:10.7.1` với digest/Image ID trong images.lock.json được
syntax_checker đối chiếu trước probe. Dùng cấu hình Probe trung tính trong
container `--network none`, không dùng candidate/reference/oracle dev và không
reset lab dự án. Probe có số liệu trung tính riêng để load daemon; không đưa
chúng vào prompt. Summary và đầy đủ stdout/stderr/exit:
[9 probe](../../runs/dev-qwen-frr-syntax-preparation-20261111-01/pinned-frr-probes/summary.json).

| Probe / ngữ cảnh | Kết quả |
|---|---|
| `bgp ebgp-requires-policy`, router bgp | parser + daemon load pass |
| `no bgp ebgp-requires-policy`, router bgp | parser + daemon load pass |
| `maximum-paths 2`, address-family ipv4 unicast | parser + daemon load pass |
| `neighbor <peer> ebgp-multihop 2`, router bgp | parser + daemon load pass |
| `neighbor <peer> maximum-paths 2`, sai ngữ cảnh | fail theo kỳ vọng |
| Bốn họ ebgp-multipath / ebgp-requires-ibgp / ebgp-requires-external / ebgp-restart, bgp và neighbor | đều fail theo kỳ vọng |

Đây là bằng chứng syntax/load, **không chứng minh mạng có BGP session hay intent
pass**, cũng không phải nạp candidate Qwen bị từ chối lên lab.

## Phiên bản, manifest và override

- `frr-system-v1`: `prompts/frr-system-v1.txt`, SHA-256 `761babde30e5a758987c5f7421d094e00abebc3aec624079b01a14d2cba781dc`.
- `frr-system-v2-ebgp-syntax`: `prompts/frr-system-v2-ebgp-syntax.txt`, SHA-256 `f8149a79dff4fca92266bb28aaa70af8b41f1c299649621e6249e814bfaa7832`.

Catalog mới `prompts/variants.json` lưu cả hai phiên bản/hash. Runner có
`--prompt-version`, mặc định `frr-system-v1`. `model_request` có đối số optional
system_prompt, caller cũ giữ nguyên payload; không sửa global SYSTEM_PROMPT hoặc
hàm parse/execution policy. Prompt được giữ trong initial messages nên áp dụng
cả generation đầu và mọi repair theo chính sách initial + latest hiện có.

Manifest vẫn schema 2, thêm metadata `prompt_selection` và `prompt_variants`
chứa version/path/hash của prompt chọn và cả hai phiên bản; `prompt_hash` cũ
vẫn tồn tại và nay luôn là hash prompt thực sự chọn. `settings.prompt_version`
là nhãn legacy từ file config, không phải lựa chọn file prompt; selection mới
là metadata xác định phiên bản hiệu lực. Các field model/options/context/seed
không đổi. Reader cũ vẫn dùng prompt_hash/settings; resume giữ so sánh manifest
chặt, đổi prompt hoặc source bị từ chối, không resume artifact lịch sử.

Tests kiểm default/explicit-v1 giống byte, v2 chỉ thêm block và không có dữ liệu
ca, initial và cả 5 repair giữ đúng prompt và A1 chỉ FAIL, hash sai bị chặn,
manifest ghi cả hai hash, resume scratch đúng prompt đạt/đổi prompt bị từ chối.
**70 unit/contract tests đạt**; tests không gọi model hoặc lab.

## Preflight và lệnh Terminal

Evidence chuẩn bị: `runs/dev-qwen-frr-syntax-preparation-20261111-01/`.
Hai manifest dry-run khác duy nhất prompt_selection/prompt_hash; catalog hai
prompt giống nhau. Unit trajectory dùng cùng candidate giả lập xác nhận request
initial và repair chỉ khác system message; input/format/options/feedback giữ
nguyên. Với candidate thật, assistant history có thể khác giữa hai nhánh do
output mới; không được gọi đó là biến thiết kế thứ hai hoặc ép cùng candidate.

Khóa lab khả dụng, không thấy runner khác. Ollama version/digest/quantization/
license/template đạt qua metadata; Batfish endpoint version hoạt động. Context
local: v1 input tối đa 3762 token, v2 3923, reserve 2048 + margin 64 trong 8192
còn ít nhất 2157 token với payload repair đã lưu. Guard vẫn đo payload sửa thật
trước từng call; không tăng context khi xung đột.

Sudo yêu cầu mật khẩu. Script đã kiểm `bash -n`, dùng interpreter
`runs/batfish-venv/bin/python`, CLI thật với budget 2048, prompt-version tương ứng,
reference `runs/dev-acceptance-v2-03/references` và fault evidence
`runs/dev-acceptance-v2-03/faults/summary.json` cho cả hai nhánh:

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash runs/dev-qwen-frr-syntax-preparation-20261111-01/run-in-terminal.sh
```

Output mới, không ghi đè/resume/retry:

- `runs/dev-qwen-frr-syntax-control-01/`
- `runs/dev-qwen-frr-syntax-treatment-01/`

Script kiểm results đủ hai ca, prompt/version/hash và budget trong mọi
request/record, A1 feedback, cùng Session restore pass sau mỗi nhánh. Exit 1 do
candidate fail vẫn tiếp tục; lỗi environment hoặc restore sẽ dừng và giữ log.
Evaluator reset/deploy theo quy trình hiện có sau syntax gate; cuối nhánh destroy
sixrouter rồi khôi phục triangle3 static base. Chưa có kết quả intent mới.


Các câu chờ sudo/chưa generation trong phần chuẩn bị là lịch sử; kết quả thực tế và kết luận hiện tại ở đầu báo cáo.
