> Batchvòng3–5 đãhoàntất,budget_exhausted_fail. Không chạy lại đểtìm pass.
> [Kết quả cuối và readiness8dev](bgp-budget-completed-and-dev-readiness-20261117.md).

# BGP02 vòng2: policy chưa sửa và ASN bị sai

Ngày ghi nhận: 2026-11-17. BGP01 đã full pass và không sinh lại.

## Kết quả đã quan sát

Vòng2 chỉ đổi một dòng ở R5: remote-as của peer10.6.5.2 từ65006 thành60006.
Đây là regression; SEND vẫn permit-all, nên năm lỗi prefixH2 giữ nguyên.
Syntax qua,khôngtimeout/contextoverflow;8418input/1844outputtoken,HTTP390giây.
Đã gửi đủ10vi phạm từlab/BF ở lượt trước. [Review](../../results/bgp-policy-round2-20261117/review.json).
Không chạy lab lại chỉ để lặp fail đã có,không đổi record gốc.

## Check public peer ASN có phiên bản

`protocol-public-peer-asn-v2` kiểm ASN numeric của neighbor đã khai báo nếu peer
khớp một đầu router trực tiếp trong topology công khai. LocalASN và ràng buộc
peering đã có trong dữ liệu từ trước;không thêm oracle mới sau khi thấy model.
Check không suy missingpeer hoặc đánh sai peer-group/multihop/dynamic external;
các dạng khác vẫn cần mandatorylab.

[Calibration6/6](../../results/bgp-policy-round2-20261117/peer-asn-calibration.json)
gồm2reference,2lỗi gieo và2candidate model.BGP01pass vẫn pass;round2BGP02 bịbắt
ASN sai. Đây là kiểm chứng source/publicfact,không phải6labruns mới.
[Impact inventory](../../results/bgp-policy-round2-20261117/peer-asn-impact.json):
quét218VN/108structured BGP rounds có đủconfig,phát hiện0/1round tươngứng;
không có oldpass trial bị ảnhhưởng. Không regrade hoặc đổi primary.

Feedback vòng3 có check ASN mới cùng5prefix violations từBFreport đúngcandidate
đã lưu. Syntax/BF nguồn không đổi,hash được đối chiếu;không gọi BF mới hoặc giả
rằng đã chạy lab cho ASN60006. Report ghi rõ phần reused vàscopev2 mới.

## Hoàn tất ngân sách dev còn lại

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
runs/batfish-venv/bin/python ops/finish_bgp_dev_repairs.py
```

Không sudo. Tối đa ba model calls,repair indices3/4/5;initialv9/model/options
không đổi,giữ latestcandidate+actualfeedback.Mỗi vòng sau lấy lỗi từ chính vòng
trước.Dừng khi đủofflinegates,chờlab;hoặc gặp environmenterror.Không tự tính
lab_not_run làfullpass. Hếtvòng5 cònfail thì kết thúcâm tính,không tăngbudget.

Scope checker đổi phiênbản từ vòng3,được công bố trongmanifest. Đây là dev
continuation,không giả làm một official trajectory với graderfrozen từround0.
Milestones chỉ phảnánh vòng đã sinh;không thêm mẫu độc lập khi có nhiều repair.

Output: `runs/bgp-remaining-repairs-20261117/summary.json`,progress.json và mỗi
round3/4/5 córequest/raw/config/report riêng.Loglaunch nằm cùng thư mụcroot.
Đã thử `--check` khônggeneration và kiểm source/tests trước bàn giao.

Nếu chỉ các vòng đã hoàn tất được lưu và cần tiếp tục:

```bash
runs/batfish-venv/bin/python ops/finish_bgp_dev_repairs.py --resume
```

Resume kiểmsourcefreeze vàhash,khôngphátlại vòng đãhoàntất. Nếu vòngdở hoặc
chưa córesponse/record đầyđủ,script giữ nguyên vàdừng đểaudit;khôngtự gọi lại
một request có thể đã chạy. Không sửa code/prompt/config khi batch đang chạy.
Sau khi hếtbudget hoặc đủoffline,cần review rồi mới chuẩn bị lab/freeze recipe
cho đối chứng đủ8dev. Không chọn best-of giữa các phiênbản.
