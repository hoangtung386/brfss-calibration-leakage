# Refactor theo `docs/protocol.md` v1.0: trạng thái và điểm cần duyệt

> **HISTORICAL — số liệu trong file này đã lỗi thời (2026-12-03).** Số test thực tế hiện là 67, không phải 54 hay 65. Hướng hiện hành ở `docs/CHOT_HUONG_A.md`; luật thí nghiệm ở `docs/protocol.md` v1.3. Không dùng file này để quyết định.

**Cập nhật (protocol v1.1, chờ duyệt):** seed chuyển sang {3, 4, 5}; hạng phạt ORDCAL chia cho N (số dòng batch). Chưa kiểm chứng ORDCAL hội tụ sau thay đổi này. Cần chạy lại prototype trên validation (mục 11) trước khi chạy đủ.

Code cũ được sao lưu tại `../_archive_cdc_before_refactor_v1/` (ngoài repo). Đường lùi nằm ở đó.

---

## 1. Đã làm

- **Cấu hình:** `configs/protocol.yaml` khớp protocol v1.0. Đã xóa `lightgbm_monotone.yaml` và `tabpfn_ensemble.yaml`. Thêm `models/ordcal.yaml`. Không gian tìm kiếm LGBM, XGB, CAT khớp §5.2 (`num_leaves` đổi sang log-int, `feature_fraction` cho LightGBM).
- **Dữ liệu:** `data/splits.py` (fold ngoài, validation nội bộ 80/20 theo chữ ký). `data/groups.py` (nhãn nhóm, chỉ số ô 45, ô cha).
- **Mô hình:** LR (lưới C), LightGBM, XGBoost, CatBoost với early stopping trên validation (tối đa 2000 vòng). ORDCAL gồm `ordcal/encoding.py`, `ordcal/penalty.py`, `ordcal/architecture.py`, `ordcal/model.py`.
- **Tuning:** `tuning/search.py` (30 cấu hình, lưới cho LR), `tuning/selection.py` (quy tắc hai bước §5.3, LR chọn theo log-loss).
- **Hiệu chỉnh:** `calibration/` có ba trạng thái: raw, isotonic toàn cục, isotonic theo ô với fallback cha rồi toàn cục. Platt đã bỏ.
- **Metrics:** ECE, slope, intercept, O/E, Brier, AUROC; GECE với quy tắc 200 dương và 200 âm; ngưỡng theo sensitivity trên validation.
- **Thực thi:** `experiments/fold.py` (không có tham số test), `evaluate.py` (đường đọc test duy nhất), `runner.py` (grid, ghi `selection/` trước khi đọc test), `ablation.py`, `leakage_audit.py`, `prototype.py`.
- **Báo cáo:** `reporting/endpoints.py` (E2 chính, E1, E3; comparator chọn theo GECE validation), `tables.py`, `figures.py`.
- **Test:** 54 test, gồm 10 test theo §9 (tên khớp). `test_protocol.py` kiểm hằng số trong code khớp `protocol.yaml`.
- **Đã xóa khỏi repo** (còn trong archive): `tabpfn_ensemble`, `monotone`, `calibration.py` cũ, `thresholds.py`, `tuning.py` cũ, `stats/tests.py` (Wilcoxon, Friedman, Nemenyi), `run_fold.py`, `pipeline.py`, `cost.py` (đổi thành `profiling.py`), `benchmark_tfm.py`, `run_cv.py`, `build_tables.py`, `build_figures.py`, các test cũ.

---

## 2. Đã kiểm chứng

- **Pytest:** 54 pass.
- **Smoke end-to-end** trên thư mục tạm `/tmp/smoke_cdc` (n_iter=1, bootstrap 50, mô hình LR, LightGBM, ORDCAL, seed 0): grid, bảng, hình, E1, E2, E3 chạy đến hết. Kết quả smoke không có giá trị khoa học (xem mục 3, điểm 1).
- **Chưa kiểm chứng:** `run_ablation.py` và `build_report.py` với đầy đủ bốn mô hình chính. Ablation chưa chạy vì đọc test.

---

## 3. Điểm cần bạn duyệt trước khi chạy chính thức

Các điểm dưới đây là chỗ code và protocol không khớp hoặc protocol còn thiếu. Mọi thay đổi cần tăng phiên bản protocol (v1.1) và ghi vào mục 12.

1. **Seed 0 đã bị đọc test.** Smoke đọc test của 5 fold seed 0, với cấu hình chưa đóng băng. Theo §10, các fold này bị đánh dấu "đã dùng". Đề xuất: chạy chính thức với seed mới (ví dụ 3, 4, 5), hoặc chấp nhận và ghi rõ trong báo cáo. Kết quả smoke không được dùng để chọn bất kỳ quyết định nào.

2. **Hạng phạt không có kỳ vọng 0 khi hiệu chỉnh tốt.** Protocol §4.1c và §9 ghi "kỳ vọng gần 0". Nhưng `Σ r²/(n+ε)` có mức sàn phương sai: khoảng 42 khi đã hiệu chỉnh, so với khoảng 171 khi lệch 0,2. Test đã sửa để kiểm kỳ vọng của phần dư `r_cb` (bằng 0), đúng với ý định. Cần quyết định: giữ công thức (sàn phương sai là một phần của hạng phạt, λ phải chọn theo đó), hay trừ phương sai để hạng phạt không chệch.

3. **Chọn trạng thái isotonic có thể lạc quan.** Calibrator được fit trên validation, rồi GECE đo lại trên chính validation đó. Isotonic theo ô gần như luôn có GECE thấp trên dữ liệu fit. Đề xuất: đánh giá trạng thái bằng cross-fit trong validation (fit một nửa, đo nửa kia).

4. **Patience early stopping của GBDT = 50.** Protocol không ghi. Hằng số nằm ở `models/base.py`. ORDCAL dùng patience 10 theo protocol. Cần duyệt giá trị 50, hoặc chọn giá trị khác.

5. **Comparator E2.** Đã triển khai: baseline có GECE validation trung bình các fold thấp nhất trong mỗi seed, lấy trạng thái đã chọn trên validation. Đây là cách hiểu gap B. Cần duyệt chính thức.

6. **Ngân sách ORDCAL vượt 24 giờ.** Smoke đo khoảng 7 phút mỗi lần fit (121 epoch đến early stopping). Với 30 cấu hình, 5 fold, 3 seed, tổng khoảng 50 giờ, chưa tính ablation. Prototype (chạy sau) sẽ cho số đo chính xác. Các phương án:
   - (a) Tối ưu code mà không đổi toán: gộp các mạng thành phần thành một phép nhân ma trận theo lô, hoặc chạy trên GPU. Ước lượng nhanh hơn vài lần.
   - (b) Giảm số cấu hình cho mọi mô hình (phiên bản protocol mới).
   - (c) Chấp nhận thời gian chạy dài.

7. **Prototype (mục 11) dừng ở điều kiện không hội tụ.** Chạy fold 0, seed 0, chỉ trên validation, `results/prototype/fold0_seed0.json`:

   | Mô hình | Thời gian fit (s) | Vòng/epoch tốt nhất | AUROC validation |
   |---|---|---|---|
   | LR | 0,5 | - | 0,807 |
   | LightGBM | 13,9 | 355 | 0,817 |
   | XGBoost | 4,7 | 357 | 0,817 |
   | CatBoost | 11,5 | 390 | 0,817 |
   | ORDCAL (λ=1, lr 1e-3, hidden 16, batch 4096) | 11,0 | 3 | 0,697 |

   Hai vấn đề:
   - **ORDCAL dừng sớm, chưa hội tụ.** Validation log-loss tốt nhất ở epoch 3 (0,397), so với 0,34 của LightGBM. Theo §11, đây là điều kiện dừng: sửa mô hình trên validation trước khi chạy đủ.
   - **Hạng phạt không chuẩn hóa theo cỡ batch.** Hạng phạt khoảng 52 ở epoch đầu so với BCE 0,46, và khoảng 4 so với BCE 0,40 về sau. Với λ ∈ {0,1; 1; 10}, hạng phạt áp đảo BCE. Đề xuất: chia hạng phạt cho số dòng trong batch, hoặc đặt lại lưới λ. Đây là thay đổi công thức, cần tăng phiên bản protocol.

   Ngoài ra, trung bình khoảng 28,6 trên 45 ô có đủ 50 dòng trong một batch 4096. Khoảng 36% ô không tham gia hạng phạt ở mỗi batch.

   Smoke đã chọn λ=0 cho ORDCAL, với AUROC validation 0,814. Nếu lưới chính thức tiếp tục chọn λ=0, đóng góp hiệu chỉnh của hạng phạt không được kiểm chứng.

   Ước tính ngân sách: một lần fit ORDCAL mất khoảng 3 đến 12 phút tùy số epoch. Với 30 cấu hình, một fold mất khoảng 3 giờ. Với 15 lần chạy, tổng khoảng 45 giờ cho ORDCAL, cộng baseline và ablation. Con số này vượt 24 giờ.

7. **Ablation và báo cáo chưa được chạy trên dữ liệu thật.** `run_ablation.py` đọc test, nên chưa chạy. `build_report.py` đã được kiểm qua smoke. Cần chạy lại sau khi có kết quả chính thức.

---

## 4. Gap đã nêu trước đó: trạng thái

- **Gap A (refit):** triển khai theo phương án (ii) đề xuất: mọi mô hình fit trên 80% train, không refit. Early stopping dùng validation, nên mô hình cuối là mô hình đã dừng.
- **Gap B (comparator E2):** triển khai như mục 3, điểm 5.
- **Gap C (bảng chính):** protocol v1.0 đã sửa §4.2 và §8.
