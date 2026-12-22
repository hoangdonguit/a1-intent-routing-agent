# Giai đoạn pilot Ollama one-pass

Phạm vi: static smoke và một lượt pilot độc lập cho từng ca dev có reference đã
kiểm syntax+lab. Không chạy eval, không sửa prompt theo đáp án, không có vòng
repair. Những lượt này không tự trở thành số liệu đánh giá cuối kỳ.

## Runtime và model

Cấu hình tái lập: [one-pass-pilot.json](../../configs/one-pass-pilot.json).

- Ollama 0.40.16: package Linux amd64 chính thức, kiểm SHA-256 release, giải nén
  vào runs/tools/ollama-0.40.16. Không chạy phần cài driver/CUDA của installer;
  chỉ dùng runtime libraries kèm package Ollama, không cài system CUDA toolkit.
- Server local 127.0.0.1:11434; model store models/ollama, một model loaded và
  một request song song; cloud inference tắt. Không có API bind ra interface công cộng.
- Model duy nhất: qwen3:4b-instruct-2507-q4_K_M, manifest digest
  0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0.
  Registry ghi 4.02B; API show làm tròn 4.0B, quantization Q4_K_M, Apache-2.0,
  context tối đa 262144. API tags ghi size thực 2,497,293,803 byte; layer tổng
  trước tải 2,497,293,316 byte (khác scope metadata), không coi hai số là cùng metric.
- Context pilot 4096, output tối đa 2048 token, temperature 0, seed 539,
  top_k 40, top_p 0.9, repeat_penalty 1.0; think=false theo capability thực,
  JSON schema output, không cung cấp tool-call API. Timeout sinh 300s; metadata 10s.

Nguồn chính thức đã kiểm trước tải:
[Ollama Linux/manual install](https://docs.ollama.com/linux),
[release 0.40.16](https://github.com/ollama/ollama/releases/tag/v0.40.16),
[tag/quantization/license](https://ollama.com/library/qwen3:4b-instruct-2507-q4_K_M),
[Qwen model/config](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507),
[Chat API và durations](https://docs.ollama.com/api/chat),
[loaded models/VRAM](https://docs.ollama.com/api/ps).

GPU quan sát ngày 2026-11-10: RTX 2050 4096 MiB, driver 580.178.04; trước cài
chỉ dùng 15 MiB. RAM available 15,690,686,464 byte; disk còn 292G tại lần đo.
Theo 36 layers × 8 KV heads × head_dim 128 × 2 (K,V) × 2 byte × 4096,
KV F16 ước tính 603,979,776 byte (576 MiB), ngoài weights và compute/runtime.
Không kết luận full GPU từ size weights. Mỗi lượt lưu GPU samples trong lúc
request, /api/ps và ollama ps sau response để quan sát GPU/CPU offload thực.
Đây là lựa chọn pilot theo tài nguyên/khả năng tái lập, không là kết luận model tốt nhất.

## Ranh giới prompt và evaluator

`one_pass.py` chỉ đọc input JSON, topology và base/ của đúng ca dev; builder
không nhận oracle hoặc solution. Provenance comments của base bị bỏ khỏi prompt,
nhưng route nền thật của regression vẫn được cung cấp. Public constraints và
routing_requirements là yêu cầu được phép. Prompt không chứa test answer/config
solution, tool feedback hoặc lịch sử các lần sinh trước.

`one_pass_pilot.py sequence` thực hiện:

1. Xác minh service version, model digest/quantization và readiness reference.
2. Reset lab về static base sạch trước mỗi lượt, ghi evidence.
3. Gọi POST /api/chat đúng một lần với input đó. Một static smoke tách nhãn;
   nếu API và initial reset hoạt động, chạy thêm một pilot độc lập cho mỗi dev:
   tổng tối đa bốn generation requests, không coi static pilot là retry để cứu smoke.
4. Lưu raw HTTP response/message trước parse. JSON sai, duplicate key, cắt output,
   thiếu router hoặc statement ngoài execution policy được ghi fail, không salvage
   bằng Markdown stripping, không gọi model lại.
5. Chỉ các config statements thuộc execution policy mới tới FRR interpreter;
   không chạy shell/exec/do từ model, không shell=True. Policy không là bằng chứng
   FRR syntax: bộ config parse được vẫn phải qua syntax_checker thật, rồi reset
   và apply lên lab sạch để evaluator chấm cùng oracle.
6. Không đưa lỗi evaluator trở lại model. repair_count/attempt_index luôn bằng 0.
   Suite kết thúc khôi phục static base; case results giữ pass/fail/environment_error.
   CLI trả 0 khi tất cả pass, 1 khi có case fail, 2 khi lỗi môi trường/restore.

Đủ output nhưng syntax sai vẫn được lưu từng router và syntax report. Khi không
có configs parse được, chúng để unavailable kèm lý do, giữ raw response. Thiếu
API metric để null và ghi lý do; chỉ dùng 0 khi API thực trả 0.

## Log và thời gian

Mỗi lượt trong runs/one-pass/<stamp>/ có settings/request/raw-response,
assistant-message, generated-configs (nếu parse/policy đạt), evaluation configs và
syntax/lab reports, model-preflight, GPU samples và loaded-model/ollama-ps snapshots.
record.json lưu token API, done/done_reason, generation_calls và unavailable reasons.

- client_latency_seconds: wall time HTTP request/response, gồm load/queue/network.
- llm_seconds = API total_duration/1e9; giữ riêng api_load_seconds,
  api_prompt_eval_seconds, api_eval_seconds. Không cộng submetrics vào HTTP latency.
- tool_seconds: reset trước generation và evaluator; eval/reset có thời gian riêng.
- total_seconds: wall time lượt gồm metadata/input/reset/client/tools/overhead.
  Final housekeeping restore thuộc sequence, ngoài total của từng trial.
- Sai khác/cached prefill hoặc trường API chưa có giữ raw response để đối chiếu;
  không tự ước lượng token/duration thiếu. Không có retry ẩn trên timeout HTTP.

## Lệnh tái lập

Từ root repo, không chạy lại sequence chỉ để chọn kết quả đẹp hơn:

```sh
timeout 1200s python3 scripts/ollama_local.py install
timeout 30s python3 scripts/ollama_local.py start
# Chỉ tải đúng một model trong cấu hình; không gọi sinh ở bước pull.
timeout 1820s python3 scripts/ollama_local.py pull
timeout 20s python3 scripts/ollama_local.py status
# Chạy terminal nếu sudo cần mật khẩu; agent không đọc/lưu mật khẩu.
sudo timeout 2400s python3 scripts/one_pass_pilot.py sequence
timeout 30s env PYTHONPATH=src python3 -m unittest discover -s tests -v
# RUN là thư mục sequence thật có summary.json:
timeout 30s env A1_PILOT_RUN=runs/one-pass/RUN PYTHONPATH=src python3 -m unittest discover -s tests/integration -p test_one_pass_evidence.py -v
```

Nếu install chưa có archive, script tải package đã pin; khi tải bị ngắt phải giữ
log/lỗi, không bỏ checksum. Service chạy dưới tài khoản người dùng, không cài
systemd/global config; PID/log tại runs/ollama-setup/. Model và binary/raw runs
bị Git ignore. Không tự dừng dịch vụ hoặc thay phiên bản của dự án khác.

Coverage evaluator hiện là syntax + lab; ECMP exhaustive và negative reachability
proof còn unsupported, chưa có Batfish. Kết quả từng ca và blocker thật được ghi
trong [progress](../progress.md), không suy từ schema output hợp lệ.
