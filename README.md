# CDC Diabetes Health Indicators: ORDCAL

Dự án dự đoán nguy cơ đái tháo đường trên dữ liệu BRFSS 2015 (CDC Diabetes Health Indicators, 253.680 dòng, 21 đặc trưng).

**Định hướng paper (v1.3, 2026-12-03): benchmark + kết quả âm.** Đóng góp là đo ảnh hưởng của lựa chọn đánh giá (dedup, chia theo nhóm) và so sánh hiệu chỉnh hậu kỳ với hạng phạt trong lúc train; ORDCAL là một trong các mô hình được đo, không phải phương pháp thắng baseline. Đọc `docs/CHOT_HUONG_A.md` trước khi làm bất cứ việc gì. `docs/protocol.md` v1.3 là nguồn có hiệu lực cao nhất về luật thí nghiệm.

## Dữ liệu

File gốc nằm ở `dataset/original.csv` và chỉ được đọc.

- Nhãn: `Diabetes_binary`, dùng dạng nhị phân (giả định tạm, chờ xác nhận theo protocol mục 12).
- Đặc trưng: 21 cột, bỏ cột `ID`.
- Dedup exact theo đặc trưng và nhãn trước khi chia: 229.474 dòng, 35.097 dòng dương.
- Chia: `StratifiedGroupKFold` 5 fold, nhóm theo chữ ký đặc trưng, lặp với seed 3, 4, 5 (protocol v1.1). Trong mỗi fold train, 20% làm validation nội bộ, cũng theo nhóm.

`references/` chứa tài liệu tham khảo, không dùng trong pipeline.

## Cấu trúc

```
configs/
  protocol.yaml     Giao thức đóng băng: seed, fold, ngân sách, endpoint
  groups.yaml       Định nghĩa nhóm tuổi, thu nhập, học vấn, giới
  models/           Không gian tìm kiếm của LR, LightGBM, XGBoost, CatBoost, ORDCAL
src/diabetes/
  data/             Đọc dữ liệu, dedup, chữ ký nhóm, chia fold, chỉ số ô (45)
  models/           Giao diện chung, LR, GBDT (có early stopping), registry
  models/ordcal/    Mã hóa thứ bậc, hạng phạt theo ô, mạng ORDCAL
  tuning/           Sinh cấu hình, quy tắc chọn hai bước (mục 5.3)
  calibration/      Ba trạng thái hiệu chỉnh: raw, isotonic toàn cục, isotonic theo ô
  metrics/          ECE, GECE, slope, O/E, AUROC, Brier, ngưỡng, net benefit
  stats/            Bootstrap theo cặp
  experiments/     fold.py (fit, không đọc test), evaluate.py (đọc test một lần),
                    runner.py (grid), ablation.py, leakage_audit.py, prototype.py
  reporting/        Bảng, hình, endpoint E1, E2, E3
  io.py             Băm, JSON, YAML, bảng
scripts/            Điểm vào CLI mỏng
tests/              Test theo mục 9 của protocol và test cho từng module
docs/               CHOT_HUONG_A.md (hướng paper), protocol.md (luật thí nghiệm), tài liệu lịch sử
dataset/            Dữ liệu gốc (chỉ đọc)
results/            Sinh ra khi chạy (không commit)
```

Quy tắc phụ thuộc:

- `fold.py` không nhận dữ liệu test. Chỉ `evaluate.predict_test` nhận dữ liệu test, và chỉ được gọi sau khi `selection` đã ghi ra đĩa.
- `models/` chỉ có `fit` và `predict_proba`. Không import `metrics/` hay `reporting/`.
- `metrics/` nhận mảng `y` và `p`, không gọi mô hình.
- `reporting/` chỉ đọc `results/`.
- `scripts/` không chứa logic nghiệp vụ.

## Cài đặt

Yêu cầu Python 3.11 trở lên.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Nếu không cài gói, đặt `PYTHONPATH=src` trước khi chạy.

## Chạy

Chạy từ thư mục gốc của repo, đúng thứ tự này. Không có đường tắt.

```bash
# 1. Ghi chỉ số fold cho từng seed
python scripts/make_splits.py

# 2. Sweep validation, KHÔNG đọc test (30 ứng viên mỗi fold)
python scripts/run_validation_search.py --models ordcal --seed 3 --fold 0

# 3. Đóng băng cấu hình đã chọn, kèm hash protocol và code
python scripts/freeze_selection.py

# 4. Official run: refit đúng cấu hình đã đóng băng, đọc test một lần
python scripts/run_grid.py

# 5. Audit rò rỉ: dedup none/exact, chia ngẫu nhiên/theo nhóm
python scripts/run_leakage_audit.py

# 6. Bảng, hình, endpoint E1, E2, E3
python scripts/build_report.py
```

Bước 4 dừng ngay nếu `code_sha256` hoặc `protocol_sha256` không khớp hồ sơ đóng băng, trước khi đọc bất kỳ dòng test nào. `scripts/_archive/` chứa prototype và ablation: lịch sử, không thuộc pipeline của paper.

Kết quả nằm trong `results/`:

- `splits/`: chỉ số fold.
- `selection/`: cấu hình, trạng thái hiệu chỉnh và ngưỡng đã chọn trên validation, ghi trước khi đọc test. Có hash protocol/code; official run không được ghi đè.
- `selection_used/`: bản ghi cấu hình thực sự dùng khi refit và đọc test, tách khỏi `selection/` để giữ bằng chứng đóng băng.
- `tuning/`: toàn bộ cấu hình thử và chỉ số validation.
- `predictions/`: dự đoán test cho mọi trạng thái hiệu chỉnh, cờ `selected` đánh dấu trạng thái đã chọn.
- `metrics/`: chỉ số theo fold.
- `tables/`, `figures/`, `endpoints.json`: sản phẩm cuối.
- `manifest.json`: hash dữ liệu và protocol, môi trường.

## Kiểm thử

```bash
pytest -q
ruff check .
ruff format --check .
```

Test kiểm tra giao thức và code, không đánh giá chất lượng mô hình. Các test chính: dedup khớp số dòng, chia không rò chữ ký, validation nội bộ tách khỏi train, mã hóa thermometer, hạng phạt theo ô, quy tắc chọn hai bước, isotonic theo ô, endpoint, và khớp hằng số trong code với `protocol.yaml`.

Code theo PEP 8 với độ dài dòng 79 ký tự, kiểm bằng ruff (cấu hình trong `pyproject.toml`).

## Trạng thái

- Protocol v1.3 (2026-12-03): hướng benchmark + kết quả âm. Xem `docs/CHOT_HUONG_A.md`.
- Sweep validation ORDCAL hoàn tất trong đêm 2026-12-03; baseline sweep đã xong. **Chưa đọc test.**
- Official run chỉ chạy sau khi `freeze_selection.py` xong và guard hash được bật (frozen refit).
- Code cũ (TabPFN, monotone, Platt, conformal, Wilcoxon) đã chuyển vào `../_archive_cdc_before_refactor_v1/`, ngoài repo.

## Giấy phép và dữ liệu

Dữ liệu gốc thuộc BRFSS 2015 của CDC. Kiểm tra điều khoản sử dụng của nguồn dữ liệu và của từng thư viện trước khi công bố kết quả.
