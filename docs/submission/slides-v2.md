# Slide 5 phút: A1 sinh cấu hình FRR từ intent (bản v2, 22/12/2026)

Có 8 slide, tổng khoảng 5 phút. Mỗi slide gồm nội dung trên màn hình và lời nói kèm thời lượng.
Số liệu lấy từ `docs/submission/report-v2.md`.

---
## 1. Bài toán (30 giây)
**Trên slide:**
- Intent tiếng Việt → cấu hình FRR cho từng router.
- Ví dụ: "H1 → H2 phải đi R1 → R3 → R2, chỉ dùng static".
- Câu hỏi: vòng kiểm chứng và tự sửa có hơn LLM sinh một lần không? Phản hồi chi tiết có hơn PASS/FAIL không?

**Lời nói:** Cấu hình định tuyến viết tay dễ sai, và LLM sinh một lần thì không biết mình sai.
Nhóm đo xem việc cho LLM kiểm chứng và tự sửa có thực sự giúp được không.

## 2. Kiến trúc (40 giây)
**Trên slide:** hình `kien-truc-v2.png`.

**Lời nói:** Intent và topology đi vào prompt, Qwen chạy local sinh JSON, codec render ra cấu hình
FRR. Cấu hình qua ba tầng kiểm chứng: parser vtysh thật, Batfish, rồi lab Containerlab với
router FRR thật, kiểm cả đường đi của gói. Nếu fail thì phản hồi quay lại cho model, tối đa 5 lần
sửa.

## 3. Bốn phương pháp và cách đo (40 giây)
**Trên slide:**
- Bảng B0 / B1 / A1 / A2: SyNET không LLM; sinh một lần; phản hồi PASS/FAIL; phản hồi lỗi có cấu trúc.
- 32 ca: 8 dev, 24 eval; 3 lượt mỗi ca.
- Prompt chỉ chỉnh trên dev; eval khóa bằng hash và chạy đúng một lần.
- Bootstrap CI 95% theo ca, sign test; lỗi hạ tầng tách riêng, không tính pass.

**Lời nói:** Điểm quan trọng là tách dev và eval, khóa giao thức trước khi chạy eval, và không
bao giờ tính lỗi hạ tầng là pass.

## 4. Dev: một câu kiến thức đáng giá hơn 5 vòng sửa (40 giây)
**Trên slide:** eBGP 14B, pass/18 ở L0 = 0, L1 = 0, L2 = 18. Thang model 4B / 7B / 14B.

**Lời nói:** FRR yêu cầu policy cho eBGP. Thiếu nó thì phiên BGP vẫn lên nhưng không trao đổi
prefix. Agent sửa 5 vòng không ra. Thêm đúng một câu quy tắc thì đạt 18/18. Nhóm công bố cả ba
mức vì câu đó gần như là đáp án.

## 5. Eval 14B: agent chưa vượt one-pass (50 giây)
**Trên slide:**
- Bảng pass/18 cho static, OSPF, path ở L1 và path ở L0 (B1 / A1 / A2).
- Mọi CI chứa 0, p = 1.
- Metric: cú pháp hợp lệ 158/159; vòng sửa TB 1,0–1,3; A2 tốn gấp 3 token B1.

**Lời nói:** Trên 18 ca eval, A2 chỉ hơn B1 ở một ca mỗi nhóm static và path. Khác biệt không có
ý nghĩa thống kê, trong khi chi phí gấp ba.

## 6. Vì sao? Dev không giống eval (50 giây)
**Trên slide:**
- Dev: 0/6 ca cần đường vòng. Eval: 15/18 ca cần.
- Lỗi điển hình: ping vẫn thông nhưng đi sai đường, nên chấm bằng ping sẽ tưởng là đúng.
- OSPF: 0/54 cấu hình dùng `ip ospf cost`.
- A1 lặp lại cấu hình trùng từng byte 39/46 lượt.

**Lời nói:** Dev đạt 100% vì dev không hề kiểm đường vòng. Model không biết cách ép đường vòng,
và phản hồi chỉ nói sai ở đâu chứ không nói sửa thế nào.

## 7. Demo (40 giây)
**Trên slide / màn hình:** phát lại bằng chứng của `evaluation_path_regression_05--A2` (L0).
Vòng 0–4 sai đường; vòng 5 đổi next hop R1 sang R3 và pass. Xem `demo-v2.md`.

## 8. Kết luận và giới hạn (30 giây)
**Trên slide:**
- Đóng góp: bộ đo ba tầng đáng tin; kết quả âm có kiểm soát; phát hiện lệch dev/eval.
- Giới hạn: 6 ca mỗi nhóm, 2 topology, eBGP eval không phủ, 14B ngoài proposal, ECMP thành E.
- Hướng tiếp: ca dev có đường vòng, phản hồi kèm cơ chế sửa, nhiều ứng viên, RAG FRR.

**Lời nói:** Đóng góp không phải một model giỏi hơn, mà là một cách đo đáng tin. Kết quả đo cho
thấy khi model thiếu kiến thức miền, vòng tự sửa chưa đủ.

---
**Câu hỏi phản biện thường gặp:**
- *Sao không thêm ca?* Mỗi topology cần lab, tham chiếu và kiểm soát riêng. Chạy 14B trên GPU 4 GB
  mất khoảng 8 ngày cho 18 ca. Thêm ca sau khi đã xem eval dễ thành chọn ca có lợi.
- *Lỗi môi trường ảnh hưởng không?* 14/162 lượt (khoảng 9%), công bố đủ, tính là không pass. Với
  10 lượt ECMP, Batfish đều báo sai đường ở các lượt đã xem. Có thể chấm lại bằng grader v2 nếu
  khai báo trước.
- *Có huấn luyện model không?* Không. Model có sẵn, chạy local; chỉ khác nhau ở phản hồi.
