# Kiến trúc repo

Tài liệu này mô tả cấu trúc hiện tại của repo sau refactor theo `docs/protocol.md` v1.0. Protocol là nguồn có hiệu lực cao nhất. Khi hai tài liệu mâu thuẫn, protocol thắng.

---

## 1. Nguyên tắc

1. **Dữ liệu gốc bất biến.** `dataset/` chỉ đọc. Manifest ghi SHA-256 của `original.csv`.
2. **Fit chỉ dùng dữ liệu fit của fold.** `experiments/fold.py` không nhận dữ liệu test. Test chỉ đi qua `experiments/evaluate.predict_test`, và hàm này chỉ được gọi sau khi `selection/` đã ghi ra đĩa.
3. **Cấu hình khai báo trong `configs/`.** Hằng số cố định trong code (số vòng, patience, số bin) được kiểm khớp với `protocol.yaml` bởi `tests/test_protocol.py`.
4. **Kết quả thô được lưu.** Mọi dự đoán test ở mọi trạng thái hiệu chỉnh nằm trong `results/predictions/`. Bảng và hình tính lại từ đây.
5. **Bảng và hình chỉ đọc `results/`.**

---

## 2. Cây thư mục

```
cdc_diabetes_health_indicators/
├── configs/
│   ├── protocol.yaml          Giao thức đóng băng
│   ├── groups.yaml            Định nghĩa nhóm và ô 45
│   └── models/                logreg, lightgbm, xgboost, catboost, ordcal
├── dataset/                   Dữ liệu gốc (chỉ đọc)
├── docs/
│   ├── protocol.md            Giao thức (có hiệu lực cao nhất)
│   ├── CHOT_HUONG_A.md        Hướng paper và phạm vi (trên protocol)
│   ├── kien_truc_repo.md      Tài liệu này
│   └── _archive/              Tài liệu lịch sử, không có hiệu lực
├── references/                Tài liệu tham khảo (chỉ đọc, không commit)
├── scripts/                   Điểm vào CLI, mỏng
│   ├── _common.py             ROOT
│   ├── make_splits.py         Ghi chỉ số fold
│   ├── run_validation_search.py  Tune trên validation, ghi results/validation_only
│   ├── freeze_selection.py    Đóng băng cấu hình + hash, ghi results/selection
│   ├── run_grid.py            Official run: refit cấu hình đã đóng băng
│   ├── run_leakage_audit.py   Audit dedup và chia
│   ├── build_report.py        Bảng, hình, E1, E2, E3
│   └── _archive/              Prototype và ablation, không nằm trên đường chính
├── src/diabetes/
│   ├── io.py                  Băm, JSON, YAML, đọc/ghi bảng
│   ├── data/
│   │   ├── load.py            Đọc CSV, kiểm schema, hằng số đặc trưng
│   │   ├── dedup.py           Dedup exact, chữ ký nhóm
│   │   ├── groups.py          Nhãn nhóm con, chỉ số ô 45, ô cha
│   │   └── splits.py          StratifiedGroupKFold: fold ngoài và validation trong
│   ├── models/
│   │   ├── base.py            Giao diện fit(X, y, X_val, y_val), predict_proba
│   │   ├── linear.py          Logistic regression
│   │   ├── gbdt.py            LightGBM, XGBoost, CatBoost (early stopping)
│   │   ├── registry.py        Tên trong config → lớp
│   │   └── ordcal/
│   │       ├── encoding.py    Thermometer, rank, z-score
│   │       ├── penalty.py     Hạng phạt smooth ECE theo ô
│   │       ├── architecture.py  Mạng cộng tính (f_j, g_p)
│   │       └── model.py         Vòng huấn luyện, early stopping, dự đoán
│   ├── tuning/
│   │   ├── search.py          Sinh cấu hình (ngẫu nhiên hoặc lưới)
│   │   └── selection.py       Quy tắc hai bước mục 5.3
│   ├── calibration/
│   │   ├── isotonic.py        Isotonic toàn cục và theo ô (có fallback)
│   │   └── states.py          Ba trạng thái: raw, iso_global, iso_cell
│   ├── metrics/
│   │   ├── calibration.py     ECE, slope, intercept, O/E, Brier, log-loss
│   │   ├── discrimination.py  AUROC, AUPRC (NaN khi thiếu một lớp)
│   │   ├── fairness.py        Nhóm con, cỡ tối thiểu, GECE, GroupEce
│   │   ├── operating.py       Ngưỡng theo sensitivity, điểm vận hành
│   │   └── decision.py        Net benefit, decision curve
│   ├── stats/
│   │   └── bootstrap.py       Bootstrap theo chỉ số, cặp
│   ├── experiments/
│   │   ├── fold.py            Fit một fold (không đọc test)
│   │   ├── evaluate.py        Dự đoán test, mọi trạng thái (chỉ đường đọc test)
│   │   ├── runner.py          Grid (mô hình, seed, fold)
│   │   ├── ablation.py        Ba biến thể ORDCAL
│   │   ├── leakage_audit.py   Audit rò rỉ
│   │   ├── prototype.py       Prototype chỉ validation
│   │   └── profiling.py       Thời gian, VRAM
│   └── reporting/
│       ├── endpoints.py       E2 (chính), E1, E3; chọn đối chiếu theo validation
│       ├── tables.py          Bảng tổng hợp
│       └── figures.py         Reliability, decision curve
├── tests/                     Test theo mục 9 của protocol và theo module
├── results/                   Sinh ra khi chạy (không commit)
│   ├── selection/             Bằng chứng đóng băng: 75 hồ sơ có hash
│   ├── validation_only/       Kết quả tune trên validation
│   ├── _archive_v12/          Toàn bộ artifact trước reset 2026-12-04
├── pyproject.toml
└── README.md
```

---

## 3. Ranh giới phụ thuộc

- `models/` không import `metrics/`, `reporting/`, `stats/`.
- `metrics/` nhận mảng `y`, `p`, không gọi mô hình.
- `calibration/` chỉ fit trên validation.
- `experiments/fold.py` không có tham số test.
- `reporting/` chỉ đọc `results/`.
- `scripts/` không chứa logic nghiệp vụ.

---

## 4. Luồng dữ liệu

Một đường duy nhất, chạy đúng thứ tự này:

```
1. make_splits.py            → results/splits/            (chỉ số fold)
2. run_validation_search.py  → results/validation_only/   (30 ứng viên/fold)
3. freeze_selection.py       → results/selection/         (cấu hình + hash, KHÔNG đọc test)
4. run_grid.py               → results/selection_used/    (refit đúng cấu hình đã đóng băng)
                             → results/predictions/, results/metrics/
5. build_report.py           → results/tables/, results/figures/, endpoints.json
```

Trong một fold:

```
original.csv → load → dedup → signature groups
  → make_folds (5 fold, theo seed)
      → split_inner (80% train, 20% validation, theo chữ ký)
          → [bước 2] fit_fold: candidates (30), chọn (sec. 5.3), chọn trạng thái (sec. 6.3)
          → [bước 4] fit_frozen: một cấu hình + trạng thái đã ghi, không chọn lại
      → predict_test: mọi trạng thái, cờ selected
  → predictions/<model>_s<seed>.parquet, metrics/<model>_s<seed>.csv
```

---

## 5. Bất biến cần giữ

- Mỗi cặp (mô hình, seed) ghi đúng một file predictions và một file metrics.
- Cấu hình đã chọn luôn ghi trước khi đọc test của fold đó.
- Nhóm chữ ký không bao giờ nằm ở cả hai phía của một ranh giới chia.
- Đổi giá trị trong `configs/` cần tăng phiên bản protocol và tạo run_id mới.
- `results/selection/` chỉ do `freeze_selection.py` ghi. Official run không bao giờ ghi vào đó.
- Official run dừng trước khi đọc test nếu `code_sha256` hoặc `protocol_sha256` không khớp.

---

## 6. Thay đổi v1.3 (2026-12-03)

- Thêm `docs/CHOT_HUONG_A.md`: hướng paper benchmark + kết quả âm, có hiệu lực cao nhất về phạm vi.
- Official run chuyển sang **frozen refit**: đọc `results/selection/`, refit đúng cấu hình, ghi bản ghi dùng-để-chạy vào `results/selection_used/`, kiểm hash trước khi đọc test. `results/selection/` là bằng chứng đóng băng, không bị ghi đè.
- Thêm endpoint B1–B3 (protocol §7.2.1) và bảng leakage audit, so sánh ba trạng thái hiệu chỉnh.
- `scripts/run_validation_search.py` + `scripts/freeze_selection.py` là đường đi chính thức trước official run; README đã cập nhật.
- `docs/thiet_ke_mo_hinh.md` (TabPFN cũ), `docs/ke_hoach_refactor.md` (số test cũ), `docs/huong_nghien_cuu.md` (bối cảnh) đã chuyển vào `docs/_archive/`.

---

## 7. Reset 2026-12-04

Repo được đặt dưới git lần đầu (tag `pre-reset`, commit `4ffc24e`) và artifact được dọn lại:

- `results/` cũ (182 MB, 9 thư mục chồng nhau) chuyển vào `results/_archive_v12/`. Không xoá gì.
- Bốn thư mục `selection*` trùng chức năng gộp còn một: `results/selection/`, dựng lại từ bản đóng băng 05:01 có đủ 75/75 hash.
- `freeze_selection.py` sinh lại hash theo cây code hiện tại (`code_hash` chuyển vào `src/diabetes/io.py` để chỉ có một nguồn). Protocol hash không đổi.
- `scripts/run_prototype.py` và `scripts/run_ablation.py` chuyển vào `scripts/_archive/`: chúng không nằm trên đường chạy chính thức.
- Official run chỉ còn một chế độ mặc định: frozen refit. `--mode tune` chỉ dùng khi cố ý tune lại, không dùng cho paper.

**Bài học giữ lại:** lần chạy 05:03–12:19 ghi đè 66/75 hồ sơ đóng băng vì `runner.py` khi đó ghi vào `results/selection/`. Từ nay bất biến ở mục 5 chặn việc này: runner chỉ ghi `selection_used/`, và dừng trước khi đọc test nếu hash lệch.
