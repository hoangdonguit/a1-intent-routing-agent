# Kết quả chốt

Số trong ô là số lượt pass, `E` là lỗi môi trường (không tính pass). Bằng chứng thô nằm ở `runs/`, không đưa lên GitHub.
Giải thích: [docs/PHAN_TICH_KET_QUA.md](../docs/PHAN_TICH_KET_QUA.md).

## Kết quả chính

| Hàng chạy | Model | B1 | A1 | A2 | A2 − B1 theo ca [CI 95%] | Tệp |
|---|---|---|---|---|---|---|
| Eval, đặc tả JSON, 24 ca | Qwen3-4B | 3/72 (18E) | 3/72 (18E) | 3/72 (31E) | xem tệp | `official-structured-20261112/` |
| Eval, câu tiếng Việt, 24 ca | Qwen3-4B | 11/72 | 12/72 (1E) | 12/72 (2E) | +0,01 [0; 0,04] | `official-vietnamese-20261114/` |
| P1, eval, 18 ca | 14B | 9/54 (1E) | 8/54 (1E) | 12/54 (12E) | mọi nhóm chứa 0 | `fresh-choice-eval-l1-*` |
| P1 mức L0, eval path, 6 ca | 14B | 3/18 | 3/18 | 6/18 | +0,17 [0; 0,50] | `fresh-choice-eval-l0-*` |
| P1, holdout, 12 ca | 14B | 6/36 | 6/36 | 6/36 | 0 | `ext-holdout-p1-*` |
| **P2, holdout, 12 ca** | 14B | 6/36 | 6/36 | **27/36** | **+0,58 [0,33; 0,83]** | `ext-holdout-p2-*` |
| P2, eval, 18 ca (hậu kiểm) | 14B | 24/54 (1E) | 27/54 (1E) | 45/54 (2E) | +0,39 [0,17; 0,61] | `eval-p2-*` |
| eBGP eval mức L2, 6 ca | 14B | 15/18 | 15/18 | 15/18 | 0 [−0,33; 0,33] | `eval-ebgp-*` |
| P2, OSPF mới, 5 ca | 14B | 3/15 | 3/15 | 10/15 | +0,47 [0,20; 0,80] | `ext2-tri-ospf-*` |
| P2, mạng 6 router, 12 ca | 14B | 0/36 | 0/36 | 13/36 (3E) | +0,36 [0,11; 0,61] | `ext2-six-p2-20261227.json` |
| P1, mạng 6 router, chỉ A2 | 14B | – | – | 0/36 | – | `ext2-six-p1a2-*`, `ext2-six-p2-vs-p1-*` |

B0 (SyNET): static 18/18; path 18 E do Batfish sập, chấm lại từ bằng chứng đã lưu đạt 18/18
(`structured-saved-recovery-20261116/`); OSPF và eBGP không hỗ trợ.

**So sánh chính (khai báo trước theo nhóm):** A2 của P2 so với A2 của P1 trên holdout: static +0,75 [0,25; 1], path +1,00 [1; 1],
OSPF 0 [0; 0]. Gộp 12 ca +0,58 [0,33; 0,83], sign test p = 0,016 (phân tích bổ sung). Tệp `ext-holdout-p2-vs-p1-20261222.json`.

## Thí nghiệm phụ

| Thí nghiệm | Kết quả | Tệp |
|---|---|---|
| Bỏ next hop khỏi phản hồi, 8 ca holdout | A2 21/24 so với 24/24 | `ablation-nonh-vs-p2-20261226.json` |
| Thêm bảng cost OSPF vào phản hồi | 9/15 so với 10/15, không giúp | `ext2-tri-ospf-20261226.json`, `ospf-*` |
| Kiểm soát bộ chấm | Tham chiếu pass, cấu hình sai bị bắt | `eval-controls-v2-20261222.json`, `extension-controls-v2-20261221.json` |
| Thống kê ghép cặp của hai lượt chính 4B, khảo sát Việt–Anh | | `acceptance-20261114/` |

`evaluator-resolution-20261113/` và `proposal-source.json` là tệp phụ trợ cho mã nguồn và nguồn gốc proposal.
Tệp đã đóng thì không sửa; phân tích mới ghi ra tệp mới.
