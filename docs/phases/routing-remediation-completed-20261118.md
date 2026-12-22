# Nghiệm thu routing remediation — 2026-11-18

Workflow recovery02 hoàn tất8entries,0modelcalls tronglab, không có exception. Hai reference fullpass; hai fault được phát hiện đúng ở cả BF/lab; ba modelcandidate static fullpass với0disagreement. BGP01saved candidate giữenvironment_error với2disagreements. Hai bước restoreexit0 trong phạm vi lifecycle/smoke đã ghi; không dùng chúng thay full intent verdict.

| Mục | Kết quả |
|---|---|
|Static01 reference / lỗi gieo|Pass / fail đúng kỳ vọng|
|BGP01 reference / lỗi gieo|Pass / fail đúng kỳ vọng|
|Static01 sinh mới, endpointview|Fullpass|
|Static01 sửa từ cấu hình model lỗi|Fullpass|
|Static02 sinh mới, endpointview|Fullpass|
|BGP01 candidate tranh chấp|Environment error;2bất đồng còn mở|

## Bằng chứng model tự sửa

Nguồn lỗi thật:`runs/dev-task-aware-controlled-20261118/dev_static_01-B1-0/round-0`. Rawresponse cũ được giữ nguyên làm assistant message trong request sửa; rawresponse mới chứa completeconfigs trùng byte với candidate được chấm thật. Ba endpoint đều có syntax/protocolscope/Batfish/lab pass, path evidence đầy đủ. Không dùng referenceconfig để tạo payload.

**Giới hạn:** đây là diagnostic đổi biểu diễn topology công khai; không phải vòng sửa của một A2trajectory đã khóa cùng initialrequest. Ba cấu hình thuộc2ca, không là3ca độc lập hoặc3repeat đầy đủ. Chưa thay kết quả72dev hay216/288official cũ. Kết quả này chứng minh khả năng thực hiện, chưa chứng minh tăng tỷ lệ tự sửa của A2.

## Phần BGP còn lại

Hai bất đồng tái hiện đúng các thuộc tính: `R2:prefix:192.168.2.0/24` và `traffic:0:reachability`; labpass/Batfishfail. Không phải lỗi transport hay parserwarnings. Đồng thời cả hai tool đều phát hiện thiếu192.168.1.0/24 ởR3/R4/R5 và192.168.3.0/24 ởR4, cùng thiếu kết nối chiều về. Vì vậy chưa có bằng chứng rằng chỉ sửa adapter sẽ làm candidatepass. Không đổi verdict hoặc chọn phía thuận lợi.

BGP02policy vẫn chưa được model sửa đúng trong các diagnostic trước; controlreference đạt không chứng minh model đã thành công. Cần calibration riêng về origination/export/import trên candidate tranh chấp trước khi đổiadapter; sau đó kiểm tra giải pháp sinh/sửa policyBGP02 trêndev. Các lần thử đầy đủ vàliteraledit thất bại giữ nguyên.

## Bước tiếp theo

Không chạy lại lệnh lab vừa hoàn tất. Đã có đủ bằng chứng chốt endpointview là thay đổi đáng đưa vào recipe dev tiếp theo. Cần cùng initialinput/model/prompt/options giữaB1/A1/A2, tối đa5repairs và3repeat trước khi kết luận cải thiện; chưa chạy eval mới. BGP cần xử lý semantic/policy trước, không lặp lại generation cùng điều kiện đã thất bại.

[Audit, source/evidence hashes, diff cấu hình trước–sau](../../results/routing-remediation-completed-20261118/audit.json). Rawsummary:`runs/routing-remediation-lab-20261118-02/replay/summary.json`. Source/code/plancheck đạt; không có sửa code hoặc modelgeneration trong lượt audit này. Chưa sẵn sàng nộp.
