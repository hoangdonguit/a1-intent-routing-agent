# Tái lập thí nghiệm

## 1. Không cần lab hay model

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
python3 scripts/validate_benchmark.py
python3 scripts/validate_extension_benchmark.py
```

## 2. Chuẩn bị máy

```bash
python3 scripts/preflight.py                      # chỉ đọc, báo thành phần còn thiếu
python3 scripts/install_containerlab.py           # Containerlab cục bộ
python3 -m venv runs/batfish-venv
runs/batfish-venv/bin/pip install -r tools/batfish-requirements.lock.txt
python3 scripts/prepare_synet.py                  # chỉ cho B0
```

Batfish: xem [batfish.md](batfish.md). SyNET: xem [synet.md](synet.md). Model: Ollama 0.40.16 với các tag ở
[MOI_TRUONG.md](../MOI_TRUONG.md).

## 3. Kiểm bộ chấm trước khi gọi model

```bash
sudo runs/batfish-venv/bin/python scripts/eval_controls.py --help
sudo runs/batfish-venv/bin/python scripts/extension_controls.py --help
sudo runs/batfish-venv/bin/python scripts/extension2_controls.py --help
```

Mọi cấu hình tham chiếu phải pass và cấu hình nền hoặc gieo lỗi không được pass.

## 4. Các hàng đã chạy

Mỗi hàng có một trình chạy `ops/run_fresh_choice_<hàng>.sh` với các lệnh `setup`, `check`, `run`, `status`, `stop`, `recover`,
`resume`. Bảng hàng và thư mục run: [ops/README.md](../../ops/README.md).

Các hàng đã đóng không chạy lại. Manifest của chúng khóa hash toàn bộ mã nguồn tại thời điểm chạy, nên sau khi dọn repo ngày
28/12/2026, `check` và `resume` của các hàng cũ sẽ từ chối. Đây là hành vi đúng. Muốn chạy mới: tạo trình chạy mới với tên và
thư mục output mới, khai báo giao thức trước rồi mới chạy.

## 5. Phân tích từ bằng chứng đã lưu

```bash
python3 scripts/metrics_fresh_choice.py runs/<run> --out <tệp-mới>.json
python3 scripts/analyze_fresh_choice.py runs/<run> --out <tệp-mới>.json
python3 scripts/compare_fresh_choice_arms.py --arm X=runs/<run1> --arm Y=runs/<run2> --compare X:A2-Y:A2 --out <tệp-mới>.json
python3 scripts/demo_fresh_choice.py runs/<run> <ca>--<phương pháp>--<lượt>
```

`analyze_fresh_choice.py` cần đủ B1, A1, A2. Với hàng chỉ có A2, dùng `compare_fresh_choice_arms.py`.
