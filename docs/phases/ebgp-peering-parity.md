# Đồng bộ yêu cầu peering eBGP — 2026-11-12

**READY cho thiết kế đã freeze**, chưa chạy benchmark chính thức. Chỉ làm rõ
ràng buộc peering công khai đã tồn tại; không đổi oracle/reference/fault/evaluator.

## Yêu cầu chuẩn và bằng chứng

Cả6 evaluation và2 dev eBGP dùng sixrouter, ASN cố định R1..R6 =65001..65006.
Có7 link router–router, tất cả nối hai ASN khác nhau. Vì vậy trên chính dataset
này, “mọi link router” và “mọi link liên AS giữa các router” là cùng một tập S:

| Phiên bắt buộc (ở cả hai đầu) | Endpoint vật lý |
|---|---|
| R1 ↔ R2 | R1 eth1 ↔ R2 eth1 |
| R2 ↔ R3 | R2 eth2 ↔ R3 eth1 |
| R3 ↔ R4 | R3 eth2 ↔ R4 eth1 |
| R4 ↔ R5 | R4 eth2 ↔ R5 eth1 |
| R5 ↔ R6 | R5 eth2 ↔ R6 eth1 |
| R6 ↔ R1 | R6 eth2 ↔ R1 eth2 |
| R2 ↔ R5 | R2 eth3 ↔ R5 eth3 |

Không gồm link router–host, không chọn subset theo ca hoặc đường traffic.
Mỗi phiên yêu cầu IPv4 eBGP, Established, local/remote ASN theo hai router.
Lab checker hiện có kiểm đủ từng đầu peer và ASN, không chỉ đếm phiên.
Checker duyệt mọi router link (không lọc ASN), nhưng đã xác minh mọi link đều
liên AS; không khẳng định tương đương trên topology tương lai có link cùng AS.

| Case ID | Structured trước | Vietnamese trước | Hai mode sau | Kết nối phải giữ (có hướng) | Prefix LAN cấm export |
|---|---|---|---|---|---|
| evaluation_ebgp_prefix_01 | Thiếu scope explicit | Mọi link router: S | S, cả2 đầu | H2→H3 | Không |
| evaluation_ebgp_prefix_02 | Thiếu scope explicit | Mọi link router: S | S, cả2 đầu | H1↔H2 | H3 |
| evaluation_ebgp_prefix_03 | Thiếu scope explicit | Mọi link router: S | S, cả2 đầu | H1↔H2, H1↔H3, H2↔H3 | Không |
| evaluation_ebgp_prefix_04 | Thiếu scope explicit | Mọi link router: S | S, cả2 đầu | H2↔H3 | H1 |
| evaluation_ebgp_prefix_05 | Thiếu scope explicit | Mọi link router: S | S, cả2 đầu | H1↔H2, H2↔H3 | Không |
| evaluation_ebgp_prefix_06 | Thiếu scope explicit | Mọi link router: S | S, cả2 đầu | H3→H1 | H2 |

Một chiều không được đổi thành hai chiều. Required_path rỗng ở các ca này,
regression_checks rỗng; giữ toàn bộ traffic công khai, interface addressing và
host gateway. Không thêm yêu cầu kết nối ngoài danh sách. Policy cấm export
áp **outbound trên mọi phiên eBGP ở mọi router**; reference có EXPORT out trên
mọi peer. Tất cả LAN vẫn được originate theo public advertise_hosts, nhưng LAN
bị cấm không được quảng bá ra ngoài và không được router khác học qua BGP.
Oracle prefix_checks kiểm presence/absence/protocol ở router xa, không kiểm dòng
cấu hình policy cụ thể; có thể có cách triển khai khác cho cùng yêu cầu.

Đối chiếu reference từng router: đủ14 khai báo peer đúng endpoint/ASN, không
thiếu/thừa và EXPORT out trên từng peer. Đối chiếu live reference controls:
14/14 bgp_peer checks pass cho mỗi ca eval, expected=observed ở cả hai đầu.
Oracle traffic khớp public spec; prefix inventory khớp deny_export_hosts và
remote LAN requirement. Không phát hiện mâu thuẫn intent/oracle/reference cần
người dùng quyết định. Yêu cầu không được chọn từ config dễ pass hơn: scope
đã có trong intent và checker trước sửa, reference chỉ là đối chứng độc lập.

Bằng chứng giữ riêng:
- `runs/evaluation-peering-parity-20261112-01/before.json`: public trước sửa,
  link/traffic/prefix inventory, kiểm reference và hashes nguồn trước sửa.
- `peer-checks.json` cùng run:84 peer findings thật của6 reference eval,
  đường dẫn controls result và evidence từng check.
- `runs/evaluation-controls-review-20261112-01/review.json`: đủ24 reference/fault
  case và restore; không ghi đè hoặc biến review cũ thành kết quả mới.

## Thay đổi tối thiểu, giữ tương đương hai mode

Chỉ8 public.json của nhóm eBGP (2 dev +6 eval):
- Structured thêm bgp.peering_scope=all_inter_as_router_links và
  bgp.peering_endpoints=both_ends.
- Vietnamese đổi câu chung thành “Thiết lập phiên eBGP IPv4 ở cả hai đầu của mọi
  link router–router có ASN khác nhau trong topology, dùng ASN cố định được cung
  cấp riêng; quảng bá LAN H1/H2/H3.”

Schema bổ sung2 constant field bắt buộc trong bgp. Generator được cập nhật
cùng field/câu để tái dựng dữ liệu; không chạy generator để ghi lại các nhóm khác.
Không thêm peer IP tính sẵn, next-hop đáp án hoặc cú pháp FRR vào một mode.
Không thay template prompt v1/v2, model/options/topology-view/output budget.
Public deny_export_hosts giữ nguyên; không thêm inventory riêng của grader.
Sau bỏ đúng2 field và hoàn nguyên đúng1 câu, mỗi public.json bằng bản trước.
Tất cả public của static/OSPF/path_regression giữ nguyên byte.

## Kiểm tra tới payload và evidence

81 tests pass; schema validate32 public cases, validator split/fingerprint/path
đạt:8 dev/24 eval,6 eval/nhóm. Dựng payload cả2 mode cho24 eval +2 dev eBGP,
lưu dưới public-inputs/<case>/<mode>.json trong run mới. Field/câu xuất hiện
đúng payload, topology/base/ASN/options/system giữ đồng nhất giữa hai mode.
Max initial2086→2104 token; mọi payload được đếm đủ bằng tokenizer pin, còn
chỗ cho2048 output +64 margin trong8192 context. Không gọi model để đếm.
Repair vẫn có guard như trước, không giả định mọi repair chắc chắn vừa context.

Evidence binding của runner: manifest hash dataset/code/prompt mới; trước model
runner kiểm reference result pass +đủ ba tool, fault split/case coverage và
all_assertions_pass/coverage. Runner **không** bắt public bytes của reference run
phải bằng dataset mới và không có luật buộc rerun chỉ vì input clarification.
Không nới/bỏ bất kỳ check sẵn có nào.

Để reuse có căn cứ thay vì chỉ tin status, parity-audit.json lưu:
- hash topology, base, oracle, reference, config/tool/policy và grader/fault code
  khớp controls run trước; chỉ generator/official launch script thay trong scripts;
- byte-diff public chỉ2 ràng buộc nói rõ scope +1 câu, yêu cầu được chấm không đổi;
- reference frozen configs khớp reference hiện tại24/24; result và fault SHA256
  từng ca, đủ24 reference pass và24 target fault fail đúng như review thật;
- Git index hash không đổi. Manifest tổng code cũ không bằng mới do generator và
  launcher thay: đã giải thích khác biệt, không tuyên bố toàn source không đổi.

Vì evaluator dùng asns/prefix/traffic không đổi và không đọc2 field mới để thay
nghĩa check, evidence cũ `runs/evaluation-controls-official-01/` vẫn áp dụng.
Không sửa controls manifest, không tạo pass giả, không cần sudo/rerun controls.
Đây là review equivalence + reuse evidence thật, không phải live integration mới.

## Freeze và lệnh đã cập nhật

Freeze mới `runs/evaluation-peering-parity-20261112-01/` có snapshot.json,
parity-audit.json, decision.json READY, tests.log, validation.json và hai thư mục
structured-manifest/vietnamese-manifest (chỉ --manifest-only).
Dataset aggregate SHA256 (compact sorted map path→file SHA):
`d4306c8ac758081ee0fac39e57329b8fb610a5808c1580db2a4b5a09b81d767e`.
Snapshot aggregate:
`fc82b7438aeea39e14382ee72990a26023b10643cead16b8c04e1a98374c4a61`.
Hash từng file và công thức trong snapshot; manifest dataset index file không
đổi vì inventory không đổi, hash public thực tế đã được khóa riêng.

`scripts/run_official_evaluation.sh` đã trỏ gate/snapshot sang freeze mới.
Lệnh chuẩn bị để dùng khi bắt đầu benchmark (CHƯA thực thi):

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
bash scripts/run_official_evaluation.sh
```

CLI bên trong vẫn structured B0 B1 A1 A2 rồi Vietnamese B1 A1 A2, repeat3,
v1/2048, cùng evidence controls đã xác minh, output mới
runs/evaluation-official-structured-01 và runs/evaluation-official-vietnamese-01.
504 trial,432 Qwen trajectory, tối đa1872 generation; không đổi quy tắc resume,
retry, coverage B0/ECMP, thống kê/mẫu số hay thời gian ước lượng đã ghi readiness.
Gate hash phải khớp snapshot trước mọi run; nếu source thay thì review/freeze mới,
không sửa snapshot lịch sử để lách gate.

Chưa chạy script benchmark chính thức, Qwen eval, solver eval hoặc controls mới.
Không commit/push; artifact và index giữ nguyên. git diff --check đạt.
