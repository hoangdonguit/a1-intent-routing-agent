# A1 — NT539.R11, Nhóm 12
Sinh cấu hình FRR từ intent có kiểm chứng tự động.
Hoàng Xuân Đồng · Nguyễn Trường Huy.
Bản nghiệm thu kỹ thuật: chưa sẵn sàng nộp.

## Bài toán và cam kết
IPv4 static, OSPF, eBGP/prefix, path và regression.
32 ca:8 dev+24eval;4 nhóm cân bằng.
PDF nộp: SyNET bắt buộc; VI–EN dev bắt buộc;6–8B mở rộng.

## Vòng sinh–kiểm–sửa
Intent + topology + base → Qwen → FRR syntax/daemon gate.
Lab sạch + Batfish → feedback → tối đa5lần sửa.
Pass cần đủ evidence; timeout/unsupported/disagreement không pass.

## Đối chứng công bằng
B0 SyNET gốc: structured,coverage12/24 ca; token N/A.
B1 một lần; A1 PASS/FAIL; A2 lỗi có cấu trúc.
Cùng input/model/initial prompt/options; oracle tách model payload.

## Vietnamese primary:216 lượt
B1=11 pass/61 fail; A1=12 pass/59 fail/1 env; A2=12 pass/58 fail/2 env.
Không có fail→repair→fullpass; mọi pass ởr0.
Paired delta+1.39điểm%,CI95%[0;4.17]; không suy tương đương từCI chứa0.

## Chi phí và hồi quy
Mean total seconds B1/A1/A2:52.23 /286.87 /338.87.
Mean repairs:0 /4.125 /4.139; thành công đều0 repair.
VN path regression:18/18,17/18+1unavailable,18/18 preserved lab.
Structured mỗi nhánh Qwen:15preserved/3breakage trên 18 trial path.

## Structured và SyNET
288 trial:27 pass/140 fail/85 env/36unsupported.
B0:18 pass/36unsupported/18 env; không là baseline tiếng Việt.
85error endpoints re-evaluate riêng:27P/51F/7E;228repair thiếu không nội suy.
Giữ primary; đánh giá lại24 ca đã xem phải ghi re-evaluation.

## BGP: chỗ sai đã chứng minh
Established không đồng nghĩa prefix exchange: BGP01 có 14 Policy/0 received.
Batfish cũ vẫn pass khi bỏ import/export;12 controls riêng trước/sau.
V3 mô hình implicit deny:12/12 controls khớp lab,0disagreements.
8ref/8 fault đạt;26 candidate regrade6 pass/20 fail/0 env; old6/18/2giữ nguyên.

## Dev và tự sửa: kết quả tách phiên bản
V1: B1=9/24pass,A1=9/24,A2=12/24;Static01 A2 tự sửa fullpass ở3repeat.
Task-aware72:45P/23F/4E;B1/A1/A2 đều15/24, chưa thấy lợi ích tự sửa.
OSPF/path đạt; static01 và BGP còn lỗi. Không ghép best-of giữa versions.
Endpointview diagnostic:3staticcandidate/2ca fullpass; gồm1repair,4controls đạt.
Đổi publicrepresentation nên không tính thành A2benchmark mới.
BGP01candidate task-aware còn2disagreements cùng các prefixfail đồng thuận.

## Điều kiện nghiệm thu còn lại
85endpoint re-evaluation:27P/51F/7E, không đổi primary hoặc sinh228repair thiếu.
B0/B1common sensitivity12ca:36/36 và6/36pass; công khai phiên bản/nguồn.
V4 đủ72lượt:30P/33F/9timeout; OSPF tăng nhưng static/path giảm.
Không thay v1 mặc định;177core+18ops tests đạt.
19labentries:8controls đúng;modelvẫnfail;v5guardnonconnectedorigination.
VI–EN:4cặp đãreplay; mỗi ngôn ngữ1/4pass,0env; không suy tương đương.
Fresh-host lab và video/demo trực tiếp còn mở; công bố cả kết quả âm.
