# Fixture parser FRR 10.7.1

Các tệp là output thật của FRR 10.7.1, dùng để kiểm thử parser offline. Fixture không phải bằng chứng
tích hợp và không phản ánh trạng thái lab hiện tại.

| Tệp | Nguồn |
|---|---|
| `ospf-neighbors.json` | `show ip ospf neighbor json` trên R1, ngày 10/11/2026, suite `20261110T140258-814250+0700`, lệnh 0232 của ca OSPF |
| `interface-addresses.json` | `docker exec clab-a1-triangle3-R1 ip -j -4 address show` sau lần khôi phục cuối của pilot cũ (11/11/2026). Dùng để kiểm parse địa chỉ phụ và trạng thái link |
| `bgp-summary.json`, `bgp-routes.json` | JSON thô của R1 trên lab sáu router, trong `runs/dev-acceptance-v2-01/references/dev_ebgp_prefix_01/lab/`. FRR 10.7.1 trả summary theo address family ở cấp ngoài cùng (không nằm trong `ipv4Unicast`). Chỉ dùng kiểm chuẩn hóa và điều kiện sẵn sàng prefix |
