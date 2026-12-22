# A1: Sinh cấu hình định tuyến FRR từ intent, có kiểm chứng tự động và tự sửa

NT539.R11, Nhóm 12: Hoàng Xuân Đồng (23520297), Nguyễn Trường Huy (23520639).
Bản thảo v2 ngày 22/12/2026. Bản này thay bản thảo 16/11 (`report.md`, giữ nguyên làm lịch sử).
Mọi con số đều kèm đường dẫn tới bằng chứng trong repo. Kết quả âm được giữ nguyên.

## 1. Bài toán và động lực

Người vận hành mô tả mạng bằng tiếng Việt, ví dụ: "H1 tới H2 phải đi H1 → R1 → R3 → R2 → H2,
chỉ dùng static". Từ đó cần sinh cấu hình FRRouting cho từng router. Viết tay dễ sai. LLM sinh
một lần cũng sai, và không tự biết mình sai.

Đề A1 (★★★) yêu cầu một agent sinh, kiểm chứng rồi tự sửa, và so với baseline LLM sinh một
lần. **Câu hỏi nghiên cứu:**
- Khi có vòng kiểm chứng và phản hồi, tỉ lệ intent được thỏa mãn tăng bao nhiêu so với sinh một lần?
- Phản hồi có cấu trúc có tốt hơn phản hồi chỉ PASS/FAIL không?

Proposal không hứa agent luôn thắng; kết quả âm là kết quả hợp lệ.

**Phạm vi:** IPv4 với static, OSPF, eBGP/prefix policy, ràng buộc đường đi và bảo toàn kết nối
cũ (regression). VLAN và ACL lọc gói nằm ngoài phạm vi; lọc prefix không được coi là firewall.

- **Đầu vào:** topology, cấu hình nền và intent (có cấu trúc, hoặc tiếng Việt end-to-end).
- **Đầu ra:** cấu hình đầy đủ cho từng router, cùng trạng thái `pass` / `fail` / `environment_error`
  và bằng chứng của từng vòng.

## 2. Thiết kế hệ thống

![Hình 1. Kiến trúc hệ thống](kien-truc-v2.png)

**Luồng xử lý:** intent + topology + cấu hình nền → prompt (có version và hash) → Qwen chạy local
qua Ollama → JSON → codec render ra cấu hình FRR → kiểm chứng ba tầng → kết luận → phản hồi
(nếu là agent) → sinh lại. Lần sinh đầu có `repair_count = 0`; tối đa 5 lần sửa, tức tối đa 6
lần sinh.

**Bốn phương pháp:**

| Mã | Mô tả | Phản hồi |
|---|---|---|
| B0 | SyNET gốc (bộ tổng hợp hình thức, commit `8d5c424e`), không LLM | — |
| B1 | Qwen sinh một lần | Không |
| A1 | Agent sinh – kiểm chứng – sửa | Chỉ chuỗi `FAIL` |
| A2 | Agent sinh – kiểm chứng – sửa | Lỗi có cấu trúc: tool, thiết bị, thuộc tính, kỳ vọng, quan sát |

B1, A1 và A2 dùng cùng input, model, tham số sinh và oracle; chỉ khác loại phản hồi.

**Ba tool kiểm chứng** (tool nào cũng phải có bằng chứng thì mới được pass):
1. `syntax_checker`: parser vtysh và nạp daemon thật của FRR 10.7.1 (image đã khóa). Chỉ cấu hình
   qua bước này mới được nạp lên lab.
2. `batfish_verifier`: Batfish phân tích RIB, reachability và đường đi.
3. `lab_ping_tester`: lab Containerlab chạy container FRR thật. Reset sạch mỗi lượt, chờ hội tụ có
   timeout, kiểm RIB, ping, traceroute và bắt gói để có **bằng chứng đường đi**. Ping thông không
   đủ để kết luận đúng đường.

**Quy tắc an toàn đo lường:**
- Oracle và cấu hình tham chiếu độc lập với LLM và không bao giờ nằm trong payload gửi model.
- Lỗi hạ tầng (timeout, Batfish không phản hồi, container lạ trên máy, ECMP không chứng minh được
  mọi nhánh) là `environment_error`, không bao giờ tính là pass.
- Bất đồng giữa Batfish và lab được giữ nguyên, không chọn bên có lợi.
- Runner hash-seal mã nguồn, prompt và cấu hình trước mỗi run.
- Có lệnh dừng, khôi phục và tiếp tục an toàn. Một lượt bị gián đoạn được ghi E, không được thử
  lại ngầm.
- Guard dừng khi model gửi lại đúng request cũ, hoặc trả lại cấu hình trùng từng byte (`cycle`).

## 3. Dữ liệu, môi trường và giao thức đánh giá

**Benchmark:** 32 ca do nhóm tự xây (`data/benchmark/`, seed 539). Có 4 nhóm tác vụ, mỗi nhóm 2
ca dev và 6 ca eval. Hai topology:
- triangle3 (3 router, host H1–H3) cho static, OSPF và path;
- sixrouter (6 router, nhiều AS) cho eBGP.

Kiểm soát bộ chấm trên 24 ca eval: 24 cấu hình tham chiếu đều pass, và 48 cấu hình lỗi cố ý đều
bị bắt (`runs/evaluation-controls-official-01`).

**Môi trường:** i5-11400H, RAM 24 GB, RTX 2050 VRAM 4 GB, Ubuntu 24.04, Docker 29.1.3, Ollama
0.40.16 (`docs/environment.md`). Temperature 0, seed 539. Model gồm:
- Qwen3-4B-Instruct-2507 Q4_K_M: primary, theo hướng pilot của proposal;
- Qwen2.5-7B và Qwen2.5-14B Q4_K_M: khảo sát mở rộng.

14B nằm ngoài khoảng 4B (pilot) và 6–8B (khảo sát) của proposal. Nhóm thêm nó để tách lỗi do
model yếu khỏi lỗi do hệ thống. Lưu ý 4B (Qwen3) khác họ với 7B và 14B (Qwen2.5).

**Giao thức đánh giá:**
- Mỗi ca và mỗi phương pháp chạy 3 lượt từ lab sạch.
- Prompt chỉ được chỉnh trên 8 ca dev.
- Mỗi hàng eval được khai báo và khóa bằng hash trước khi chạy, và chỉ chạy một lần
  (`docs/GIAO_THUC_DANH_GIA.md`, `.lock.json`).
- Thống kê theo ca: tỉ lệ pass của ca, bootstrap CI 95% theo ca (10.000 mẫu, seed 539), số ca
  tốt/bằng/kém, sign test chính xác.
- Ở temperature 0 các lượt lặp gần như giống hệt, nên không coi 3 lượt là 3 mẫu độc lập.
- Mẫu số và số `environment_error` luôn được công bố. E được tính là không pass (cận dưới).

## 4. Kết quả

### 4.1 Primary (Qwen3-4B, 24 ca eval)

Nguồn: `results/official-structured-20261112/trials.csv` và `results/official-vietnamese-20261114/summary.json`.

| Structured, pass/18 | B0 | B1 | A1 | A2 |
|---|---|---|---|---|
| static | 18 | 3 | 3 | 3 (E 3) |
| OSPF | unsupported | 0 | 0 | 0 |
| eBGP | unsupported | 0 | 0 | 0 (E 10) |
| path | E 18 (Batfish không phản hồi) | E 18 | E 18 | E 18 |

- **Tiếng Việt end-to-end** (72 lượt mỗi phương pháp): B1 11, A1 12 (E 1), A2 12 (E 2). Vòng sửa
  trung bình khoảng 4,1, nhưng không có lượt nào chuyển từ fail sang pass.
- **B0 trên phần chung** (12 ca static/path, path chấm lại từ bằng chứng đã lưu): 36/36 pass. B1
  kém B0 với hiệu −0,83, CI [−1; −0,58] (`docs/B0_COVERAGE.md`).

### 4.2 Dev: thang gợi ý và thang model (8 ca dev, không so trực tiếp với primary)

Chẩn đoán chi tiết ở `docs/CHAN_DOAN_V3.md`. Với 14B, static, OSPF và path đạt 6/6 mỗi phương
pháp. eBGP phụ thuộc mức gợi ý:

| eBGP 14B, pass/6 (B1, A1, A2) | Nội dung prompt | Kết quả |
|---|---|---|
| L0 | Prompt gốc | 0, 0, 0 |
| L1 | Thêm bảng liên kết router công khai | 0, 0, 0 (A2 có 4 E) |
| L2 | Thêm 1 câu quy tắc FRR: peer thiếu import hoặc export binding thì không trao đổi prefix | 6, 6, 6 |

- **Nguyên nhân L0/L1 hỏng:** FRR bật `ebgp-requires-policy`. Phiên BGP lên Established nhưng
  không nhận prefix (pfxRcd = 0) vì thiếu route-map. Ở L0 còn có một peer sai trên liên kết R2–R5.
- **Câu L2 gần như là đáp án** và được viết sau khi xem lỗi dev, nên cả ba mức đều được công bố.
- **Thử thêm phản hồi peer–liên kết cho A2** (L0): vẫn 0/18. Model lặp lại peer sai. Đây là kết
  quả âm và được giữ.

**Thang model (mức L2, pass/6 cho B1, A1, A2):**

| | 4B | 7B | 14B |
|---|---|---|---|
| static | 0, 0, 0 | 6, 6, 6 | 6, 6, 6 |
| OSPF | 6, 6, 6 | 4, 3, 3 | 6, 6, 6 |
| eBGP | 0, 0, 0 | 1, 0, 0 | 6, 6, 6 |
| path | 3, 3, 6 | 3, 3, 3 | 6, 6, 6 |

Ở 4B, A2 cứu được path_01 nhờ phản hồi next hop. Đây là tín hiệu A2 > B1 duy nhất trên dev, và
chỉ dựa vào 1 ca.

### 4.3 Eval với Qwen2.5-14B (hàng khóa M1-L1 và M1-L0)

Nguồn: `results/fresh-choice-eval-l1-{analysis,metrics}-*.json` và `results/fresh-choice-eval-l0-*.json`.
Eval chỉ phủ static, OSPF và path. **eBGP eval không phủ**, vì loader và grader eBGP mới hỗ trợ dev.

| Pass/18 (E) | B1 | A1 | A2 | A2 − B1, CI 95% |
|---|---|---|---|---|
| static (L1) | 0 | 0 | 3 (E 7) | +0,17 [0; 0,5] |
| OSPF (L1) | 3 (E 1) | 3 | 3 (E 1) | 0 [0; 0] |
| path (L1) | 6 | 5 (E 1) | 6 (E 4) | 0 [0; 0] |
| path (L0) | 3 | 3 | 6 | +0,17 [0; 0,5] |

Mọi sign test có p = 1. Không phương pháp nào hơn có ý nghĩa thống kê.

**Metric bắt buộc của đề A1** (Eval L1, mỗi intent = một trajectory):

| | Intent thỏa mãn | Cú pháp hợp lệ, lần sinh đầu | Vòng sửa TB (max) | Token vào/ra TB | Thời gian TB |
|---|---|---|---|---|---|
| B1 | 9/54 | 52/53 | 0 | 1600 / 491 | 187 s |
| A1 | 8/54 | 53/53 | 1,00 (3) | 3649 / 1008 | 333 s |
| A2 | 12/54 | 53/53 | 1,28 (3) | 4837 / 1148 | 412 s |

- **Chi phí:** A2 tốn khoảng 3 lần token và 2,2 lần thời gian so với B1, đổi lấy thêm 3 lượt pass
  (đều ở static_01).
- **Environment error (14/162):** 10 lượt A2 gặp ECMP mà lab không chứng minh được mọi nhánh (ở các
  lượt đã xem, Batfish báo sai đường); 1 lượt do container lạ; 2 lượt do lệnh dừng; 1 lượt do máy sập.

### 4.4 Phân tích lỗi

Chi tiết ở `docs/CHAN_DOAN_EVAL_L1.md`.

1. **Dev và eval lệch phân phối.** Không ca dev static/OSPF/path nào yêu cầu đường vòng; 15/18 ca
   eval có yêu cầu này. Ca eval pass gần như trùng với 3 ca chỉ cần đường trực tiếp. Ngoại lệ là
   path_05, ca có bảng liên kết hoặc được A2 sửa. Điều này giải thích vì sao dev đạt 100% mà eval chỉ
   0–33%, và nó là lỗi thiết kế chia dev/eval của benchmark.
2. **Model không suy luận được đường vòng.**
   - Static: cấu hình vẫn ping thông nhưng gói đi đường trực tiếp. Nếu chỉ chấm bằng ping, các cấu
     hình này sẽ bị tính là đúng.
   - OSPF: không cấu hình nào trong 54 lượt dùng `ip ospf cost`.
3. **Vòng sửa không hội tụ.**
   - A1 chỉ nhận `FAIL` và trả lại cấu hình trùng từng byte trong 39/46 lượt không pass.
   - A2 nhận đúng đường mong muốn và đường quan sát, nhưng thường vẫn lặp lại cấu hình cũ.
   - Trường hợp sửa thành công rõ nhất là `evaluation_path_regression_05--A2` ở L0. Sau 4 lần sai,
     ở vòng 5 model đổi next hop của R1 sang 10.0.13.2 (qua R3) và pass.
4. **Nút thắt là kiến thức miền, không phải số vòng lặp.** Một câu kiến thức FRR (L2) đưa eBGP dev
   từ 0 lên 18/18, trong khi 5 vòng phản hồi không làm được điều đó.

## 5. Giới hạn và rủi ro

- **Mẫu nhỏ:** 6 ca eval mỗi nhóm, các lượt lặp gần như giống hệt, nên CI rất rộng. Kết luận đúng
  là "chưa thấy khác biệt", không phải "không có khác biệt".
- **Chỉ 2 topology**, mỗi nhóm tác vụ một topology. 32 ca mở rộng (`data/extension/`) đã sinh
  nhưng chưa được kiểm chứng bằng lab.
- **Dev không đại diện cho eval** (mục 4.4). Prompt được chỉnh trên dev nên có rủi ro overfit.
  Bổ sung ca dev có đường vòng sẽ là thay đổi sau khi thấy eval, và phải công bố như vậy.
- **Gợi ý L2 mạnh** và chỉ thử trên dev; eBGP eval chưa phủ.
- **Model 14B nằm ngoài phạm vi proposal**, và khác họ với 4B.
- **Grader trả E khi gặp ECMP.** Grader đã khóa nên không sửa giữa chừng. Chấm lại offline bằng
  grader v2 phải khai báo trước trong phụ lục.
- **B0 chỉ phủ 12/24 ca**; số path của B0 là chấm lại từ bằng chứng đã lưu, không phải run mới.
- **Rủi ro vận hành:** chạy 14B trên GPU 4 GB rất lâu (Eval L1 kéo dài 12–20/12); thay đổi mạng hoặc
  Docker trên máy làm hỏng kiểm tra cô lập.

## 6. Kết luận và đóng góp

1. **Một hệ thống đo đáng tin.** Bộ đo kiểm chứng ba tầng với lab thật, oracle độc lập và E được
   tách riêng. Nó bắt được các cấu hình "trông đúng" nhưng sai: ping thông mà sai đường, hoặc BGP
   Established mà không có prefix.
2. **Một kết quả thực nghiệm có kiểm soát.** Với Qwen local ≤14B, vòng tự sửa (A1, A2) không vượt
   sinh một lần (B1) có ý nghĩa thống kê trên eval. A2 hơn B1 ở đúng 1 ca mỗi nhóm static và path,
   với chi phí khoảng 3 lần token. SyNET vượt LLM trên phần nó phủ, nhưng không phủ OSPF và eBGP.
3. **Bài học phương pháp.** Tách dev/eval và khóa giao thức đã phát hiện được việc dev không đại
   diện cho eval. Nếu không làm vậy, nhóm đã kết luận sai rằng hệ thống đạt 100%.

**Hướng phát triển** (mỗi hướng là một thí nghiệm mới, khai báo trước):
- bổ sung ca dev có đường vòng;
- phản hồi kèm phản ví dụ và cơ chế sửa (cost, next hop);
- sinh nhiều ứng viên ở temperature > 0 để bộ kiểm chứng chọn;
- tra cứu tài liệu FRR (RAG);
- topology mới và runner eBGP eval;
- grader v2 cho ECMP.

## 7. Tái lập

- README và lệnh chạy: `ops/run_fresh_choice_eval_l1.sh` và `ops/run_fresh_choice_eval_l0.sh`
  (`prepare|check|run|stop|status|recover|resume`).
- Phân tích: `scripts/analyze_fresh_choice.py` và `scripts/metrics_fresh_choice.py`.
- Phát lại bằng chứng không cần model hay lab:
  `python3 scripts/demo_fresh_choice.py runs/fresh-choice-eval_l0-20261212-01 evaluation_path_regression_05--A2--0`.

**Tài liệu tham khảo:**
- Đề NT539.R11 mục A1.
- Proposal nhóm 12.
- NetConfEval (CoNEXT 2024).
- SyNET (El-Hassany và cs., CAV 2017).
- Tài liệu FRRouting 10.x và Batfish.
