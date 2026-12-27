# Trình chạy thí nghiệm

Các hàng dưới đây đều đã đóng. Mỗi trình chạy có tệp `.sh` (lệnh cho người dùng) và `.py` (chương trình), nhận lệnh `setup`,
`check`, `run`, `status`, `stop`, `recover`, `resume`. Chạy lab cần sudo.

| Hàng | Trình chạy `run_fresh_choice_…` | Thư mục `runs/fresh-choice-…` |
|---|---|---|
| P1 trên eval, mức L1 | `eval_l1` | `eval_l1-20261212-01` |
| P1 trên eval, mức L0 (path) | `eval_l0` | `eval_l0-20261212-01` |
| P1 trên holdout | `ext_p1h2` | `ext_holdout_p1-20261221-02` |
| P2 trên ext-dev | `ext_v14d`, `ext_v14o` | (phát triển) |
| P2 trên holdout | `ext_v14h` | `ext_holdout_v14-20261221-01` |
| P2 bỏ next hop | `ablation_nonh` | `ablation_nonh-20261223-01` |
| P2 trên eval | `p2_eval` | `eval_p2-20261222-01` |
| eBGP eval, lượt 1 và lượt 2–3 | `ebgp_eval_v2`, `ebgp_eval_r23` | `eval_ebgp-20261223-02`, `eval_ebgp-20261224-03` |
| OSPF mới; phản hồi cost | `ext2_tri_ospf_p2`, `ext2_tri_ospf_cost` | `ext2_tri_ospf_p2-20261225-01`, … |
| Mạng 6 router: P2; đối chứng P1 | `ext2_six_p2`, `ext2_six_p1a2` | `ext2_six_p2-20261225-01`, `ext2_six_p1a2-20261226-01` |

## Các tệp còn lại

- `ext_v14.py`: ghép pipeline P2. `eval_common.py`, `ext_common.py`, `ext2_common.py`: nạp ca, ECMP v2.
- `run_fresh_choice_dev_v2.py`: vòng lặp sinh, chấm, sửa.
- `*_dev*`, `unified_*`, `*_7b_*`, `fresh_bgp_dev.py`, `patch_contract_study.py`…: lớp nền mà pipeline cuối còn gọi tới. Không xóa
  dù tên giống bản thử nghiệm.
- `stop_soon_v2.sh`: dừng an toàn ngay sau khi chấm xong vòng hiện tại.

Sau khi dọn repo, `check` và `resume` của các hàng đã đóng sẽ từ chối vì mã nguồn khác lúc khóa. Muốn chạy mới, xem
[hướng dẫn](../docs/huong-dan/tai-lap-thi-nghiem.md).
