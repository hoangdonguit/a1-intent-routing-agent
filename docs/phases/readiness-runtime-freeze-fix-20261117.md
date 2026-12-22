# Sửa freeze nhầm runtime Containerlab; giữ8reference đã đạt

Ngày ghi nhận: 2026-11-17. Lỗi ở orchestrator do thu thập cả runtime như source,
không phải reference bị fail. Root workflow02 đã chạy8/8reference fullpass,
restore0/0,nhưng bịsourceguard chặn trước fault stage.

## Nguyên nhân và thay đổi

Bốn file thay đổi đúng lúc deploy/reset:
`.state.clab.yaml` và `topology-data.json` dưới hai thư mục `labs/.../clab-*`.
Chúng là Containerlab runtime và đã bịGitignore;source collector cũ dùngrglob
không phân loại nên freeze nhầm. Không nới lỏng hash cho source thực.

Freeze policy mới `source-only-exclude-containerlab-runtime-v2` chỉ loại thưmục
`clab-*` nằm dưới labs vàcache đã loại từ trước. Vẫn giữ `.clab.yml`,images.lock,
startup scripts vàmọi code/testcase/oracle/config. Test tái hiện runtime thayđổi
không chặn;đổi imagepin vẫn bị chặn. Không xóa hoặc di chuyển runtime.

## Audit và reuse

[Audit](../../results/readiness-runtime-freeze-fix-20261117/audit.json):434source
files,477reference evidence files;14runtime files bịloại khỏi sourcefreeze.
Támreference cóđủbốn toolpass,checks/evidence tồn tại;configlabkhớpreference
độclập hiện tại. Tấtcảsource/input/grader trongplan cũ khôngđổi,ngoại trừ
orchestrator đang sửa vàruntime đượcphânloại rõ. Hash controller trước/sau
vàhashplan được lưu. Không đổi plan/workflowblocked hoặc reports củaoutput02.

Bản03 giữ reference tại chỗ,khóahash477file vàghi `references_reused=true`.
Faultcontrols chưa chạy,không được tính làpass. Không reclassify BGP02 model
budgetfail;controls là kiểm chứng côngcụ/đápán thamchiếu,không phải LLMsuccess.

## Lệnh tiếp đã chuẩn bị

```bash
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
sudo runs/batfish-venv/bin/python ops/run_dev_readiness.py run --out runs/dev-final-readiness-20261117-03
```

Đã chạy prepare/check không quyền. Lệnh kiểmBFhealth,REUSE8reference đúnghash,
chỉchạy8fault mới,sauđó đòi target được cảlab/BF phát hiện vàrestore đạt.
Không có modelstage. Output03 riêng,vẫn sourcefreeze sau từngstage;runtime
không còn đượcfreeze nhưngparent evidence vàsource thực giữhash chặt.

Kếtquả ở `runs/dev-final-readiness-20261117-03/workflow.json`,logfaults ở
`faults.log`. Không chạy lạioutput02 hoặc sửa code/prompt/config trong khi chạy.
Nếu workflow tiếp bịblocked,giữ mọi artifacts đểaudit,không xóa đểretry.
