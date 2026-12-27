# Kiến trúc

![Kiến trúc](bao-cao/graphics/kien-truc.png)

## Luồng một lượt chạy

1. Dọn lab, dựng container mới.
2. Ghép đầu vào: prompt hệ thống, sơ đồ mạng, bảng liên kết router, cấu hình nền, đặc tả. Không có oracle hay tham chiếu.
3. Qwen (Ollama, temperature 0, seed 539) trả JSON đúng lược đồ.
4. Cấu hình trùng với một vòng trước thì dừng (`stagnated`).
5. `syntax_checker`, rồi kiểm phạm vi giao thức. Không đạt thì fail, không đưa lên lab.
6. `lab_ping_tester` và `batfish_verifier` chấm cùng bộ cấu hình theo cùng oracle.
7. Gộp kết quả thành `pass`, `fail` hoặc `environment_error` (E).
8. Nếu fail và còn ngân sách (tối đa 5 lần sửa): A1 nhận `FAIL`, A2 nhận lỗi có cấu trúc, quay lại bước 2. B1 dừng ngay.

## Thành phần và mã nguồn

| Thành phần | Tệp |
|---|---|
| `syntax_checker`, `lab_ping_tester` | `src/a1_intent_routing/verifiers.py` |
| Đường đi từ gói bắt được (thứ tự TTL) | `src/a1_intent_routing/packet_capture.py` |
| `batfish_verifier` | `src/a1_intent_routing/batfish.py` |
| Chấm riêng cho eBGP (prefix thực gửi) | `src/a1_intent_routing/bgp_export.py`, `bgp_hybrid_eval.py` |
| Gộp kết quả, phát hiện bất đồng | `src/a1_intent_routing/evaluation.py` |
| Thứ tự chấm một cấu hình | `scripts/benchmark_evaluator.py` |
| Phản hồi A2 của P2: router lệch đầu tiên, next hop | `src/a1_intent_routing/path_deviation_feedback_v2.py` |
| Bản bỏ next hop (ablation) | `src/a1_intent_routing/path_deviation_feedback_v2_nonh.py` |
| eBGP: quyết định JSON → lệnh FRR, sửa từng phần | `src/a1_intent_routing/bgp_fresh_choice.py`, `fresh_choice_controller.py` |
| Ghép pipeline P2 | `ops/ext_v14.py` |
| Vòng lặp sinh, chấm, sửa, dừng, chạy tiếp | `ops/run_fresh_choice_dev_v2.py` |
| B0 SyNET | `src/a1_intent_routing/synet.py`, `tools/synet/` |

Tên tệp có `dev_v2`…`dev_v9` là các lớp kế thừa nhau: pipeline cuối vẫn gọi chúng nên được giữ.

## Quy tắc kết luận

| Tình huống | Kết luận |
|---|---|
| Đủ công cụ, mọi kiểm tra đạt và có bằng chứng | pass |
| Có kiểm tra fail, bằng chứng đủ, không bất đồng | fail |
| Thiếu công cụ, thiếu bằng chứng, tính năng không hỗ trợ, hoặc Batfish và lab bất đồng | E |
| Lab thấy ECMP | P1 trên eval: E. Từ holdout trở đi (ECMP v2): fail nếu Batfish chứng minh có đường sai, còn lại E |

E luôn nằm trong mẫu số và không bao giờ tính là pass.
