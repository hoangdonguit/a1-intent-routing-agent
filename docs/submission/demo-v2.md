# Kịch bản demo v2 (22/12/2026)

## A. Demo chính: phát lại bằng chứng (không gọi model, không cần sudo, khoảng 1 phút)

Demo này an toàn để trình bày trực tiếp: nó chỉ đọc bằng chứng đã lưu và không đổi lab.

```
python3 scripts/demo_fresh_choice.py runs/fresh-choice-eval_l0-20261212-01 evaluation_path_regression_05--A2--0
```

Những gì cần chỉ ra khi chạy:
1. **Intent:** H1 → H2 phải đi R1 → R3 → R2, chỉ dùng static.
2. **Vòng 0:** lab và Batfish cùng báo gói đi H1 → R1 → R2 → H2, tức sai đường dù ping vẫn thông.
3. **Vòng 1–2:** cấu hình render ra không đổi. Phản hồi có cấu trúc chưa đủ để model sửa.
4. **Vòng 3:** model thêm BGP và bị chặn `protocol_scope`, vì ca chỉ cho phép static. Đây là bộ kiểm
   chứng làm đúng việc của nó.
5. **Vòng 5:** dòng `ip route 192.168.2.0/24` của R1 đổi next hop từ 10.0.12.2 sang 10.0.13.2 (đi qua R3), và pass.

Thông điệp: vòng kiểm chứng–sửa **có thể** cứu được một cấu hình, nhưng ở eval đây là trường hợp
hiếm. Hãy kết nối với slide 5–6.

So sánh với ca B1 cùng intent, sinh một lần và fail:
```
python3 scripts/demo_fresh_choice.py runs/fresh-choice-eval_l0-20261212-01 evaluation_path_regression_05--B1--0
```

## B. Demo thống kê (khoảng 30 giây)
```
python3 scripts/metrics_fresh_choice.py runs/fresh-choice-eval_l1-20261212-01 | head -60
python3 scripts/analyze_fresh_choice.py runs/fresh-choice-eval_l1-20261212-01 | head -40
```

## C. Demo chạy thật (tùy chọn, cần sudo, không nên chạy trong giờ báo cáo)

Gọi 14B mất 2–4 phút mỗi lần, nên chỉ quay video trước. Các run eval đã khóa không được chạy lại.
Muốn quay video một lượt chạy thật thì cần một run dev riêng, chuẩn bị mới. Hãy hỏi trước khi làm,
vì việc này cần sudo và lab.

## Ghi chú trung thực
- Phần A là **phát lại**, không phải tự sửa trực tiếp. Khi trình bày phải nói rõ điều này.
- Ca được chọn để demo là ca sửa thành công duy nhất dùng hết ngân sách sửa trên eval. Đó là
  trường hợp minh họa, không đại diện cho tỉ lệ chung (A2 path L0: 6/18).
