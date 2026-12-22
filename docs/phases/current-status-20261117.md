# Tình trạng A1 — 2026-11-17

Nguồn nghiệm thu: bản đã nộp Group12_Proposal.pdf và đề A1; bảng yêu cầu chi tiết
ở [acceptance](../acceptance/README.md). Ước lượng dưới đây không phải điểm môn,
không thay bảng nghiệm thu; loại demo trực tiếp, vẫn tính tái lập và hoàn thiện
bộ nộp. 6–8B/UI/fine-tuning không thuộc mẫu số bắt buộc.

## Sáu đầu việc và ước lượng mức hoàn thiện

Trọng số do người rà soát đặt để mô tả khối lượng, không phải rubric của Thầy.

| Đầu việc | Trọng số | Ước lượng hoàn thiện | Bằng chứng / phần còn thiếu |
| --- | ---: | ---: | --- |
| Calibration eBGP/verifier | 15% | 95% | 12 controls BF/lab thống nhất; scope direct IPv4 rõ. Kiểm lại controls nếu đổi grader |
| Survey dev | 10% | 100% | 4 cặp VI–EN,8replay:VI/EN mỗi1P/3F/0E. Không suy ngôn ngữ tương đương |
| Generation, feedback, trajectories | 25% | 75% | Demo self-repair Static01 có fullpass; BGP01v6 fullpass. BGP02 còn leak và hai repairdiagnostics lặp config |
| Freeze/evaluation | 20% | 70% | Primary216VN/288structured giữ nguyên;85endpoint đã regrade. Recipe mới chưa khóa/đánh giá đồng bộ;228repair chưa sinh không nội suy |
| Metric/thống kê | 15% | 90% | Token/time/repairs/regression/CI theo ca có; còn thống nhất bảng cuối theo từng phiên bản |
| Repo/tái lập/bộ nộp | 15% | 80% | 142tests+3ops;README/report8trang/slides10trang có. Chưa nghiệm thu fresh-host và review bộ nộp cuối |

Tổng có trọng số82.5%, làm tròn **83%**, khoảng hợp lý **80–85%**. Đây là mức
hoàn thiện artifact/quy trình không tính demo trực tiếp, không là tỷ lệ pass.
Chưa sẵn sàng nộp; checkpoint hành chính cần nhóm tự xác nhận.

## Những kết quả phải trình bày riêng

| Nguồn | Pass | Fail | Environment error | Ghi chú |
| --- | ---: | ---: | ---: | --- |
| Vietnamese primary216 |35|178|3|Số liệu gốc,không thay bằngdev |
| Structured primary288 |27|140|85|Thêm36unsupported;không gộp unsupported thànhfailLLM |
| Devv1,72 |30|40|2|B1=9P,A1=9P,A2=12P;Static01 tựsửathật |
| Devv4,72 |30|33|9|OSPF18/18;static/path giảm;9errorHTTPtimeout |
| VI–EN full replay8 |2|6|0|Mỗi ngôn ngữ1/4;không generationmới |
| BGPv6 full replay2 |1|1|0|BGP01pass,BGP02prefixleak;không fullcampaign |

Các hàng chồng lắp hoặc khác version/mode, không cộng thành một tỷ lệ chung.
Hai repairdiagnostics BGP02 từ cùnginitialcandidate đều fail;không phải hai
vòng nối tiếp.85structured saved endpoints regrade27P/51F/7E là sensitivity,
không thay primary85error hoặc đại diện agent trajectory đã hoàn tất.

## Thứ tự hoàn thiện tiếp

1. Sửa generation/repair policy trên dev: làm rõ prefix bị cấm, prefix-list,
   route-map và outbound attachment; giữ peering và prefix cho phép. Không
   rewrite config model bằng reference. Hai biến thể feedback vừa đo đều không
   cải thiện; không tăng repeat mù với request tương đương.
2. Đối chứng recipe ứng viên trên đủ8dev,đặc biệt static/path từng regression;
   nếu chọn prompt theo nhóm phải công bố là recipe mới và đo thực tế. B1/A1/A2
   cùnginitialinput/model/options;B1 mộtcall,haiagent cùngmax5repair.
3. Khi qua dev: khóa code/prompt/adapter/model/settings. Lập danh sách chính xác
   các lượt phục hồi và repair chưa sinh. Nếu chạy24eval đãxem thì gọi rõ
   re-evaluation, giữ run riêng, không best-of. Giữ primary dù kết quả kém.
4. Kết xuất bảng metric/CI cuối theo phiên bản vàmode; chỉ tính vòng đã sinh,
   giữnull/unsupported/env,bootstrap theo ca. Không lấy devdiagnostic làm kết
   quả đánh giá độc lập hoặc gộp các nhóm phiên bản thành hybrid chưa chạy.
5. Kiểm chứng tái lập từ source/dependency sạch, controls thật vàrestore;
   hoàn thiện README/report/slides, rà diff/nhóm commit đề xuất. Không tựcommit.

Không bắt buộc mọi intent phải pass hay agent luôn hơn baseline. Kết quả âm
được chấp nhận về phương pháp nếu phép đo đầy đủ, công bằng và báo cáo trung thực;
điều đó không thay thế phần chức năng hoặc sản phẩm còn thiếu bằng chứng.

Bằng chứng: [BGP lab](../../results/bgp-peer-v6-20261117/lab-summary.json),
[repair comparison](../../results/bgp-peer-v6-20261117/repair-feedback-comparison.json),
[VI–EN](../../results/language-lab-20261117/summary.json),
[devv4](../../results/dev-v4-20261117/summary.json),
[source sạch](../../results/bgp-peer-v6-20261117/source-check-explicit-repair/summary.json).
