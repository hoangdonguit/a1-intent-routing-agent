# Môi trường

Quan sát trên máy chạy thí nghiệm, tháng 11–12/2026. Phần mềm được ghim phiên bản và digest.

| Thành phần | Giá trị |
|---|---|
| Máy | Intel i5-11400H, RAM 24 GB, GPU RTX 2050 4 GB, Ubuntu 24.04 |
| FRR | 10.7.1, image ghim digest trong `labs/*/images.lock.json` |
| Host trong lab | Alpine 3.24.4 |
| Containerlab | 0.83.0, cài cục bộ bằng `scripts/install_containerlab.py` |
| Batfish | Image ghim digest trong `configs/batfish.json`; pybatfish trong `tools/batfish-requirements.lock.txt` |
| Ollama | 0.40.16, chạy cục bộ ở 127.0.0.1:11434 |
| Model chính theo proposal | `qwen3:4b-instruct-2507-q4_K_M`, context thực tế 8192 |
| Model P1, P2 | `qwen2.5:14b-instruct-q4_K_M` (digest `7cdf5a01…`), context 12288, num_predict 4096 |
| Khảo sát | Qwen2.5-7B Q4_K_M, chỉ trên dev |
| B0 | SyNET commit `8d5c424e…`, Python 2.7.18, Z3 4.8.5, trong container |

- Proposal ghi context 4096. Thực tế dùng 8192 với 4B và 12288 với 14B, vì đầu vào kèm phản hồi vượt 4096. Độ dài được đếm
  trước khi gửi, không cắt ngầm.
- GPU 4 GB chỉ chứa một phần model 14B, phần còn lại chạy trên CPU. Thời gian đo được phụ thuộc cấu hình này.
- Temperature 0 không bảo đảm tất định tuyệt đối trên máy này (xem mục B3 của [phân tích](PHAN_TICH_KET_QUA.md)).
- Lab cần quyền root để tạo veth và network namespace; mật khẩu nhập trong Terminal, chương trình không lưu.
