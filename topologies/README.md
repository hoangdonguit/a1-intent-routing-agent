# Topology

| Tệp | Mô tả |
|---|---|
| `triangle3.json` | R1, R2, R3 nối tam giác; H1, H2, H3 nối vào eth3 của router tương ứng. Link router dùng các mạng /30 riêng; LAN là 192.168.1.0/24, 192.168.2.0/24, 192.168.3.0/24; host .10, gateway .1. Lab: [triangle3](../labs/triangle3/README.md) |
| `sixrouter.json` | Sáu router ở sáu AS (65001–65006), dùng cho các ca eBGP. Lab: [sixrouter](../labs/sixrouter/README.md) |

Validator kiểm gateway là địa chỉ của router kề trực tiếp và các subnet link không chồng lấn. Ánh xạ
interface của triangle3 đã được kiểm trên hạ tầng thật ngày 10/11/2026.
