# Giao thức đánh giá

Mỗi tệp được viết và khóa trước khi chạy hàng tương ứng. Tệp `.lock.json` ghi SHA-256 của giao thức và mã nguồn liên quan.

| Tệp | Hàng chạy |
|---|---|
| `GIAO_THUC_DANH_GIA.md` | P1 trên eval: L1 (18 ca) và L0 (6 ca path) |
| `GIAO_THUC_PHU_LUC_1.md` | Tập mở rộng, ECMP v2, P1 trên holdout |
| `GIAO_THUC_PHU_LUC_1b.md` | Tiêu chí kiểm soát v2 cho ca OSPF |
| `GIAO_THUC_PHU_LUC_1c.md` | P2 trên holdout |
| `GIAO_THUC_PHU_LUC_1d.md` | P2 trên 24 ca eval (hậu kiểm) |
| `GIAO_THUC_PHU_LUC_1e.md` | Bỏ next hop; eBGP eval |
| `GIAO_THUC_PHU_LUC_1f.md` | Phản hồi cost OSPF |
| `GIAO_THUC_PHU_LUC_1g.md` | eBGP eval lượt 2 và 3 |
| `GIAO_THUC_PHU_LUC_1h.md` | 17 ca mới, mạng 6 router |
| `GIAO_THUC_PHU_LUC_1i.md` | Đối chứng P1 trên mạng 6 router, chỉ A2 |

Các tệp được dời từ `docs/` sang đây ngày 28/12/2026, nội dung giữ nguyên từng byte, nên đường dẫn bên trong vẫn là đường dẫn cũ.
