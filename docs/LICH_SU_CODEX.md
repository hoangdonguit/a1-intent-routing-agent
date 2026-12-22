# Lịch sử làm việc với Codex (tóm tắt)

Lập 2026-12-07 từ `docs/codex_history/codex_chat.txt` (~2780 dòng), `fresh_choice_run.log`, `README.md`,
`docs/acceptance/README.md` và các `summary.json`. Số liệu bên dưới đã đối chiếu với file `summary.json`
được dẫn, trừ khi ghi "(chat)" = chỉ lấy từ lời Codex trong `codex_chat.txt`, chưa mở lại file gốc.

## 1. Các phiên bản đã thử

| Giai đoạn | Mô hình | Phạm vi | Kết quả | Bằng chứng |
|---|---|---|---|---|
| Primary Vietnamese (eval 24 ca) | theo `docs/environment.md`: Qwen3 4B (chưa tự xác minh trong results) | 216 lượt | 35P / 178F / 3E. B1 11P, A1 12P, A2 12P | `results/official-vietnamese-20261114/summary.json` |
| Primary structured (eval) | như trên | 288 lượt | B0 18P/36 unsupported/18E; B1 3P; A1 3P; A2 3P/38F/31E | `results/official-structured-20261112/aggregates.json` |
| Task-aware dev v1 | — | 72 lượt dev | 45P / 23F / 4E; B1=A1=A2=15/24 pass, không thấy lợi ích tự sửa | `docs/phases/task-aware-dev-results-20261118.md` |
| **Hybrid 7B dev** | Qwen2.5 7B q4_K_M | 72 lượt dev | 21P / 21F / 30E. B1 3P; A1 9P; A2 9P; BGP chưa full pass | `results/dev-hybrid-completed-20261124/summary.json` |
| Unified v1 / v2 / v3 / v4 / v6 (controller IR công khai) | 4B/7B (chat) | 6 trajectory pilot mỗi bản | v1: 0P/6F (tham chiếu policy ID không tồn tại); v2: 0P/6F; v3: 0P/6F (output bị cắt 3072 token); v4: 0P/6F (hết cắt nhưng quyết định originate/import/export sai); v6: 5F/1E | `results/unified-controller-completed-20261125/`, `unified-v2-completed-20261130/`, `unified-inline-completed-20261201/`, `unified-inline-v4-completed-20261205/`, `unified-inline-v6-completed-20261206/` |
| BGP02 diagnostic 4B | Qwen3 4B | chuỗi staged, không phải score | initial fail → sửa 1 policy → 181/181 check pass, 0 bất đồng | `results/bgp02-4b-native-fullpass-20261125/proof.json` |
| **Patch-contract study** | 7B | 1 parent hiệu chuẩn, control vs treatment | control: full_pass; treatment: hết ngân sách đề xuất, cycle. Là repair từ parent, không phải fresh synthesis | `results/patch-contract-study-20261206/completed.json` |
| **Fresh-bgp** pre/post v1 → v2 → continuation | 7B | BGP02 (rồi BGP01) | v1: `invalid_full_ir` (lỗi adapter sentinel "none", từng bị gán nhầm `context_blocked`); v2: IR hợp lệ render được; continuation: BGP02 H2 export 13→28 pass/1 fail còn lại (R5 export 192.168.2.0/24 DENY nhưng PERMIT), `partial_native_progress_not_accepted` | `results/fresh-bgp-global-continuation-20261207/completed-review.json`, `results/fresh-bgp-prepost-dev-*/completed-review.json` |
| **Fresh-choice dev** (cuối cùng) | Qwen2.5 7B q4_K_M, digest `845dbda0…` | 72 trajectory dev, 178 call | **18P / 54F / 0E** — hoàn tất 72/72, restore pass, `primary_changed=false` | `runs/fresh-choice-dev-20261207-01/summary.json` |

Chi tiết fresh-choice theo nhóm (6 trajectory mỗi ô): static B1/A1/A2 = 6/6/6 pass; OSPF, eBGP/prefix,
path_regression: 0 pass ở cả ba phương pháp. Số lần sửa quan sát: OSPF A1 9, A2 16; eBGP A1 30, A2 30;
path A1 12, A2 9. Token đo thật: 461.463 input / 148.747 output. Log chat cuối phiên còn ghi "đang chạy
1/72"; `summary.json` cho thấy chạy đã xong sau đó. Nguyên nhân fail không được phân tích trong tài liệu này
(log chỉ cho thấy `syntax` và `cycle` ở path_regression_02) — **suy đoán**, chưa kiểm.

## 2. Nhận xét tổng hợp (suy từ bảng, ghi rõ mức chắc)

- Đã xác minh: static luôn đạt; OSPF/eBGP/path chưa pass lần nào ở dev fresh-choice; hybrid 7B có pass BGP chưa full.
- Đã xác minh: nhiều lần thất bại do hạ tầng/adapter (fresh-bgp v1, 30E ở hybrid), không phải năng lực model thuần.
- Suy đoán: model 4B/7B lượng tử hóa với IR/patch contract hiện tại chưa đủ để sinh đúng OSPF/BGP trong 5 lần sửa.
- Suy đoán: nhiều vòng sinh đã chuyển sang "kiểm chứng/controller" nhiều hơn là so sánh B1/A1/A2 theo proposal.

## 3. Quyết định đã khóa (không đổi)

Theo `AGENTS.md`, `README.md`, `docs/acceptance/README.md`:

1. **Primary giữ nguyên**: 216 lượt Vietnamese và 288 lượt structured, mọi kết quả âm; hash tại `results/acceptance-20261114/original-integrity.json`. Không gộp phiên bản, không coi repeat là ca độc lập.
2. **Grader/oracle/reference** độc lập với LLM; không sửa grader để đổi verdict lịch sử; oracle không vào payload model.
3. **Split**: 8 dev + 24 eval, 2 + 6 mỗi nhóm; eval không dùng để chỉnh prompt (`data/benchmark/manifest.json`: "development only; no LLM requests on evaluation").
4. **Bốn phương pháp**: B0 SyNET gốc (không thay bằng template/solver tự viết), B1 one-pass (repair_count=0), A1 PASS/FAIL, A2 structured; cùng model/input/settings; tối đa 5 sửa.
5. **Pass chỉ khi đủ kiểm tra bắt buộc có bằng chứng**; unsupported/timeout/env không là pass; bất đồng Batfish–lab được giữ.
6. **Không chạy lại** các campaign đã đóng (study-08, hybrid supervisor, unified v1–v6, fresh-bgp v1/v2); không commit/push tự động; không đưa raw runs, models, references vào Git.

## 4. Còn dang dở khi Codex dừng

- Cuối `codex_chat.txt`, người dùng hỏi tiến độ fresh-choice và vì sao fail nhiều; Codex lỗi model (`gpt-6.1-sol` không hỗ trợ) nên **chưa có phân tích** nguyên nhân fail.
- README còn mô tả "chưa sẵn sàng nộp"; chưa tích hợp kết quả fresh-choice vào `docs/progress.md`/báo cáo (chỉ có 2 lần nhắc "fresh-choice").
