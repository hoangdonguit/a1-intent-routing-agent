# Sửa lỗi kiểm nạp route-map thiếu — 2026-11-17

## Nguyên nhân đã chứng minh

Lệnh replay người dùng chạy đúng. Candidate v8 thiếu định nghĩa route-map nhưng
vẫn gắn `INBOUND`/`OUTBOUND` vào neighbor. FRR cảnh báo map không tồn tại và trả
mã 0. Gate cũ chỉ nhận một số dạng diagnostic nên cho qua. Batfish v3 dự đoán
pass; lab có 14/14 phiên Established nhưng tổng prefix nhận bằng 0, sinh 17
bất đồng. Kết quả kết hợp là environment_error. Runner dừng trước BGP02 và
restore lab thành công; traceback cuối là tín hiệu dừng, không phải nguyên nhân.

[Incident, version và hash](../../results/policy-reference-guard-20261117/incident-and-version-delta.json).
Không ghi lại verdict cũ thành fail hoặc chọn Batfish làm kết quả thuận lợi.

## Thay đổi

- Syntax checker `frr-10.7.1-loaded-policy-refs-v2` kiểm tra mọi neighbor map
  reference trên running-config sau khi nạp xong. Map còn thiếu là candidate
  fail trước lab. Không chỉ dựa vào cảnh báo tạm thời lúc load: định nghĩa sau
  attachment vẫn hợp lệ nếu map tồn tại ở trạng thái cuối.
- Adapter `frr-cumulus-policy-reference-guard-v4` bổ sung coverage guard cho map
  reference thiếu. Giữ raw queries, snapshot và predicted checks, nhưng báo
  environment_error/unsupported thay vì công nhận pass. Không sửa candidate
  hoặc thêm policy để ép pass. Projection default-policy cũ không đổi.
- Replay runner lưu `stop-reason.json`, tool statuses, số bất đồng và danh sách
  ca chưa chạy; trả exit2 khi dừng có chủ đích sau environment_error, restore
  lab như trước và không ném traceback chung cho tình huống dự kiến này.

## Calibration và phạm vi

[Calibration](../../results/policy-reference-guard-20261117/calibration-summary.json)
đạt 12/12 assertions bằng FRR thật trong container cô lập, không gọi model và
không reset topology lab. Mỗi dev BGP có reference trước/sau attachment, lỗi
thiếu import/export/cả hai và candidate v8 đã lưu. Bốn positive controls pass,
tám negative controls fail đúng gate. Sáu kiểm tra BF trực tiếp đạt kỳ vọng:
hai reference pass, bốn cấu hình map thiếu là environment_error.

Đây không phải 12 lab controls mới. Bằng chứng topology lab là incident v8 đã
chạy và calibration direct IPv4 v3 lưu trước đó. Guard mới chỉ khép trường hợp
reference thiếu, không tuyên bố mô hình Batfish đã hỗ trợ mọi semantics FRR.

[Audit impact](../../results/policy-reference-guard-20261117/official-impact.json)
quét 698 Vietnamese và 526 structured rounds có candidate, không thấy tên map
thiếu trong source configs. Đây là lexical inventory, không re-evaluation;
các round không có candidate và repair chưa sinh không được suy diễn.

## Vận hành tiếp

Không chạy lại plan v8 cũ: output đã có, source guard đã đổi. Cả hai candidate
v8 đã được kiểm tra bằng gate mới và fail trước lab, nên không cần yêu cầu
người dùng chạy lab lại chỉ để lặp lỗi. Run cũ vẫn giữ BGP01 environment_error,
BGP02 chưa chạy. Bước phát triển tiếp là model sửa đủ định nghĩa và attachment
policy qua feedback mới, rồi kiểm lại syntax/BF trước lab với plan mới.
