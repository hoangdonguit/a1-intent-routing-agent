> Readiness02 đã chạy8referencepass nhưngbịfreeze runtime chặn trướcfaults.
> Không chạy lại lệnh cũ. [Bản03 chỉtiếp faultcontrols,giữreferences](readiness-runtime-freeze-fix-20261117.md).

# Đã đo hết ngân sách BGP02; chuyển sang readiness toàn bộ dev

Ngày ghi nhận: 2026-11-17. Không tiếp tục vòng6 hoặc thay negative bằng phiên
bản thuận lợi khác. BGP01 đã có proof model tự sửa fullpass riêng.

## BGP02: endpoint fail sau năm lần sửa

| Vòng | Kết quả đã quan sát |
| --- | --- |
| Initial0 | Parser fail do context remote-as/address-family |
| Repair1 | Sửa syntax; lab/BF cùng bắt5prefixH2 bị leak |
| Repair2 | Policy không đổi; R5peerASN65006 thành60006 |
| Repair3 | Sửa lại ASN65006; config trở về đúng candidate vòng1 |
| Repair4 | Lặp nguyên config vòng3 |
| Repair5 | Lặp nguyên config vòng3 |

Tất cả response kết thúc bình thường, không phải timeout hoặc budget output.
Tổng6calls:38737input/11068outputtokens,HTTPmodel2235.28giây (~37phút15giây),
chưa gộp tool time, chuẩn bị controls hay thời gian chờ thao tác người dùng.
[Chuỗi record/metrics](../../results/bgp-dev-budget-completed-20261117/summary.json).

Endpoint được [regrade riêng](../../results/bgp-dev-budget-completed-20261117/final-regrade.json):
config cuối khớp hash với full-lab candidate vòng1; source lab/verifier liênquan
vàcase/oracle/topology còn nguyên. Dùng syntax/scope/BF vòng5 và lab evidence
đúng config đã lưu; không chạy lab/model mới, không chọn kết quả thuận lợi.
Kết quả fail,0bấtđồng. Record/raw cũ không đổi. Scopev2 từvòng3 được công bố;
đây không phải official trajectory với graderfrozen từround0, không thêm vào
216VN/288structured hoặc coi6calls là6bài toán độc lập.

## Bước tiếp theo không gọi model

Chuẩn bị toàn bộ8dev reference và8lỗi gieo trênlab sạch với checker hiện tại,
trước khi khóa recipe và làm đối chứng B1/A1/A2 đầyđủ. Cần cảcheck dương vàâm:
reference đủsyntax/scope/BF/labpass; mỗi lỗi phải được lab vàBF cùng phát hiện.
Workflow dừng nếu thiếu evidence/bấtđồng hoặc restorefail. Không có modelstage.

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python ops/run_dev_readiness.py run
```

Source/input đãfreeze và phần `prepare`/`check` không quyền đã kiểm. Output tại
`runs/dev-final-readiness-20261117-02/workflow.json`; mỗi stage có log riêng,
reference/fault có report đầyđủ. Không sửa code/prompt/config khi workflow chạy.
Nếu blocked,giữ kếtquả vàaudit; không xóa output đểretry. Old prepared plan
khôngexecuted tại thưmục khôngđuôi02 được giữ như hồ sơ superseded.

Đây là readiness trên host hiện tại vàlab đượcreset,không phải fresh-host
acceptance hoặc modelbenchmark. Bước model tiếp chỉ thực hiện sau review này,
khóa input/prompt/settings/grader vàđo đủ8dev×3methods×3repeats,không ghép
các nhóm kết quả tốt từ runkhác nhau. Hếtbudget màfail vẫn làkếtquả cần báo.
