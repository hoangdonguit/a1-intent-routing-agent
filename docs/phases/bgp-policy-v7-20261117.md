# Đối chứng policy BGP v7 trên dev — 2026-11-17

## Cơ sở thử nghiệm

V6 BGP01 fullpass; BGP02 có EXPORT nhưng neighbor vẫn ALLOWout, originR4
còn deny nhầm LANH1. Hai repairdiagnostics từ cùnginitialcandidate trả nguyên
config:structurederrorsv1 vàexplicitrepairv2. Kết quảâm giữ tại
[repair comparison](../../results/bgp-peer-v6-20261117/repair-feedback-comparison.json).

V7 thay systemprompt để nhất quán INBOUND/OUTBOUND: mọi peer attach
INBOUNDin/OUTBOUNDout; khi intent cấm export, OUTBOUND match EXPORTABLE với
deny đúng LAN host được nêu rồi permit các prefix khác. Nếu không hạn chế,
OUTBOUND permit khôngmatch. Genericgrammar không chứa tênrouter/IP/ASN đápán.
Giữ peer facts từ topology/ASNs công khai, không đọc oracle đểtạo modelpayload.

Đây là giả thuyết sửa prompt dựa trên dev, không tuyên bố đã chứng minh nguyên
nhân nội bộ model. V6/v7 request được đốichiếu bằngcode:chỉ systemprompt khác;
public input,model vàoptions bằngnhau. Có nhiều điểm diễn đạt trongsystemprompt
được sửa cùnglúc; không gán kết quả cho mộtcâu riêng.

## Kế hoạch đã khóa và evidence

Hai ca dev_ebgp_prefix_01/02, mỗi ca mộtcall,khôngchọnbest-of. Context12288,
output3072,deadline900giây,cùngseed vàpinnedmodel. Run riêng
`runs/dev-bgp-policy-v7-20261117`;không thay default hoặc primary.

[Source sạch](../../results/bgp-policy-v7-20261117/source-check/summary.json)
đạt142unit/contract,validator32case vàCLI. Modelgeneration đangđược đo,
syntax/scope/BF đạt cũngchưa làfullpass nếuchưa đủlab. Candidatefail giữ lại.
Nếuquaofflinegate,sauđó replay lab tuần tựvớihashđúng vàrestore; khicalibration
hoặcgraderthayđổi mới chạy lạicontrols liênquan, khôngbỏassertion đểcứupass.

## Việc kế tiếp theo kết quả

- Nếu cảhai offline đạt: lab cảhai; sauđó đốichứng recipe trêntậpdev đầyđủ
  theo phương pháp côngbằng, khôngnộisuy từ2ca hoặc chọn ghép nhóm chưađo.
- Nếu chỉmột/bothfail: phânloại đúng lớp,giữnegative;không tăngrepeat mù với
  request tươngđương hoặc đưa oracle/reference vào generator.
- Chỉfreeze phiênbản đượcchọn sau kiểmchứngdev; mọi24eval đãxem chạy lại
  phải làre-evaluation riêng vàgiữtoànbộprimary gốc.

## Kết quả đã đo

Cảhai v7syntax/scopepass nhưngBFfail,không chọn làmdefault. BGP01 invents
filter;BGP02 đãchặnH2 nhưngoriginatesremoteLAN,2prefixallowedchecks fail.
[Summary](../../results/bgp-policy-v7-20261117/summary.json). Không labretry
đểchọnverdict thuậnlợi. V8publichostLANfacts lànhánhdev riêngtiếp theo.
