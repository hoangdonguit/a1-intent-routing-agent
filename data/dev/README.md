# Ba ca dev ban đầu (pilot tương thích)

Thư mục giữ ba ca dev đầu tiên của giai đoạn kiểm chứng (static, OSPF, đường đi và hồi quy), dùng
cho pilot tương thích trên topology `topologies/triangle3.json`. Bộ benchmark đầy đủ 32 ca nằm ở
[data/benchmark](../benchmark/README.md); không dùng thư mục này để báo cáo kết quả.

- Input chỉ chứa yêu cầu công khai. Oracle do người thiết kế viết độc lập, nằm ở `data/oracles/dev/`
  và chỉ evaluator đọc. Cấu hình nền ở `reference_configs/<CASE_ID>/base/`; `solution/` chỉ evaluator đọc.
- Mỗi kiểm tra traffic là một chiều; chiều về là một kiểm tra riêng. `all_paths` yêu cầu mọi đường
  forwarding khả dụng khớp toàn bộ chuỗi node, nên đường ECMP né R2 không đạt. Ping không chứng minh
  đường đi: cần traceroute hoặc bằng chứng forwarding, đối chiếu với ánh xạ IP và interface.
- OSPF: single-area 0, cost 10 trên link router, LAN passive. Oracle yêu cầu route OSPF tới LAN xa
  với next hop nêu rõ; adapter kiểm RIB thực và area, không suy từ ping hay chuỗi cấu hình.
- Ca đường đi và hồi quy: nền đã có route H3↔H2; đáp án thêm route H1↔H2.
- Thiếu bằng chứng hoặc tính năng không hỗ trợ được ghi `environment_error`, không tính pass.

Quy trình kiểm chứng: [docs/phases/03-verification.md](../../docs/phases/03-verification.md).
