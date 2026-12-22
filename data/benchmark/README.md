# Benchmark 32 ca

Bốn nhóm tác vụ: static, OSPF, eBGP và prefix policy, đường đi và hồi quy. Mỗi nhóm có 2 ca dev và
6 ca đánh giá. Validator kiểm: tỷ lệ chia 8/24, topology, interface và IP, hướng traffic, tính kề nhau
của đường đi, sự tương đương giữa public và oracle, yêu cầu next hop không xung đột, không trùng kịch
bản trong cùng nhóm giữa các split.

## Cấu trúc một ca

| Tệp | Ai đọc | Nội dung |
|---|---|---|
| `public.json` | Model và evaluator | Intent tiếng Việt (`intent_vi`), đặc tả có cấu trúc |
| `base/` | Model và evaluator | Cấu hình nền của từng router |
| `oracle.json` | Chỉ evaluator | Các kiểm tra bắt buộc |
| `reference/` | Chỉ evaluator | Cấu hình tham chiếu viết tay |

Bảng kịch bản do người thiết kế viết trong `scripts/build_benchmark.py`; không dùng LLM hay SyNET
để tạo oracle hoặc tham chiếu. `intent_vi` diễn đạt đầy đủ đặc tả public, không lấy thông tin từ
oracle. Cost interface OSPF là yêu cầu cố định; ASN BGP là môi trường cố định; sự có mặt hay vắng mặt
prefix là chính sách cần đạt. Kiểm tra vắng prefix dựa trên RIB và giao thức, không phải firewall hay ACL.

## Kiểm tra

```sh
python3 scripts/validate_benchmark.py
runs/batfish-venv/bin/python scripts/benchmark_reference.py --split dev --out runs/benchmark/<thư-mục-mới>
runs/batfish-venv/bin/python scripts/benchmark_faults.py --split dev --out runs/benchmark/<thư-mục-mới>
sudo runs/batfish-venv/bin/python scripts/benchmark_lab.py --split dev --out runs/benchmark/<thư-mục-mới>
sudo runs/batfish-venv/bin/python scripts/benchmark_faults.py --split dev --lab --out runs/benchmark/<thư-mục-mới>
```

Pass cú pháp hay Batfish không có nghĩa là lab đã pass. Tập đánh giá chỉ được dùng để kiểm chất lượng
evaluator và chấm phiên bản đã khóa, không dùng để chỉnh prompt. Kết quả hai chế độ đầu vào (có cấu
trúc, tiếng Việt) báo riêng. Chỉ sửa dữ liệu khi có quyết định phương pháp được ghi nhận, giữ hash
manifest và artifact cũ.

Bộ mở rộng 24 ca (12 ext-dev, 12 holdout) nằm ở `data/extension/`, kiểm bằng
`scripts/validate_extension_benchmark.py`.
