# Giao thức thí nghiệm: benchmark đánh giá và hiệu chỉnh theo nhóm

Phiên bản: v1.3 (2026-12-03), sửa từ v1.2 để chốt hướng paper benchmark + kết quả âm. Lý do và thay đổi ở mục 12. Trạng thái: chưa chạy đánh giá trên test.
Tài liệu chỉ đạo hướng: `docs/CHOT_HUONG_A.md` (đọc trước). Tài liệu nguồn bối cảnh: `docs/huong_nghien_cuu.md`, `docs/kien_truc_repo.md`. `docs/thiet_ke_mo_hinh.md` đã lỗi thời.

Quy tắc đóng băng: sau khi người dùng duyệt, file này không sửa khi đã thấy kết quả trên tập test. Mọi thay đổi phải tăng phiên bản, ghi lý do và ngày vào mục 12. Thay đổi chỉ được làm trước khi chạy đánh giá chính thức.

Thứ tự hiệu lực: `docs/CHOT_HUONG_A.md` (hướng và phạm vi) → file này (luật thí nghiệm) → `configs/protocol.yaml` (giá trị) → các docs khác (bối cảnh).

---

## 1. Câu hỏi nghiên cứu và đóng góp

**Đóng góp chính (C-main):** một mô hình mới, được train từ đầu, có hàm mục tiêu gồm hạng phạt hiệu chỉnh theo nhóm xã hội kinh tế. Mục tiêu là giảm độ lệch hiệu chỉnh ở các nhóm thu nhập, học vấn và tuổi, mà không làm giảm phân biệt (AUROC) đáng kể.

**Câu hỏi:** Với cùng dữ liệu, cùng cách chia và cùng ngân sách tuning, mô hình đề xuất có độ lệch hiệu chỉnh theo nhóm thấp hơn các baseline mạnh nhất, kể cả khi các baseline đã được hiệu chỉnh hậu kỳ theo nhóm hay không?

**Ngoài phạm vi phiên bản này:** conformal prediction (trước đây là M2), ensemble TabPFN hoặc blend (trước đây là M4), ràng buộc đơn điệu cứng. Các nội dung này bị loại khỏi paper và khỏi code chính thức. Ràng buộc đơn điệu cứng (LightGBM monotone) cũng không nằm trong grid chính thức.

**Không khẳng định:** không khẳng định AUROC vượt SOTA. Mốc sạch quan sát được trên dữ liệu này là khoảng 0,82 đến 0,83. Không so số với bài khác khi giao thức khác.

**Định hướng paper từ v1.3:** paper là benchmark + kết quả âm, không phải paper phương pháp thắng baseline. Đóng góp gồm B1 (rò rỉ do trùng lặp), B2 (so sánh hiệu chỉnh hậu kỳ với hạng phạt trong lúc train), B3 (khả năng ước lượng calibration theo nhóm). E1–E3 vẫn được báo cáo đầy đủ, kể cả khi không đạt. Chi tiết ở `docs/CHOT_HUONG_A.md`.

---

## 2. Dữ liệu

| Mục | Quyết định |
|---|---|
| File | `dataset/original.csv`, 253.680 dòng, 23 cột |
| Bỏ | Cột `ID` (số thứ tự) |
| Đặc trưng | 21 cột: HighBP, HighChol, CholCheck, BMI, Smoker, Stroke, HeartDiseaseorAttack, PhysActivity, Fruits, Veggies, HvyAlcoholConsump, AnyHealthcare, NoDocbcCost, GenHlth, MentHlth, PhysHlth, DiffWalk, Sex, Age, Education, Income |
| Nhãn | `Diabetes_binary`. **Tạm thời dùng bản nhị phân** (1 = có đái tháo đường hoặc tiền đái tháo đường, theo mô tả biến). Đây là giả định cần người dùng xác nhận trước khi chạy (mục 12, việc 1). |
| Thiếu | Không có giá trị thiếu (đã kiểm tra). |
| Dedup | Exact trên toàn bộ 21 đặc trưng và nhãn, trước khi chia. Kết quả: 229.474 dòng, 35.097 dương (15,29%). Loại 24.206 dòng. |
| Xung đột nhãn | 1.566 nhóm có cùng đặc trưng nhưng khác nhãn (5.218 dòng). Các dòng này giữ lại, và nằm cùng fold theo mục 3. |
| Dữ liệu kiểm toán | Giữ bản không dedup (253.680 dòng) chỉ để làm kiểm toán rò rỉ (mục 9). Không dùng để huấn luyện mô hình chính. |

Kiểm tra bắt buộc trong code: số dòng sau dedup là 229.474, số dương là 35.097. Nếu không khớp, dừng và báo lỗi.

### 2.1 Nhóm con (định nghĩa trước, không đổi sau khi thấy kết quả)

Định nghĩa khớp với `configs/groups.yaml` hiện có. Số liệu dưới đây là trên toàn bộ 229.474 dòng sau dedup.

| Nhóm | Mã gốc | Nhãn | N | Dương | Tỷ lệ dương |
|---|---|---|---|---|---|
| Tuổi | 1–3 | 18–34 | 22.598 | 532 | 2,4% |
| Tuổi | 4–5 | 35–44 | 26.269 | 1.674 | 6,4% |
| Tuổi | 6–8 | 45–59 | 67.673 | 9.054 | 13,4% |
| Tuổi | 9–10 | 60–69 | 58.771 | 12.164 | 20,7% |
| Tuổi | 11–13 | 70+ | 54.163 | 11.673 | 21,6% |
| Thu nhập | 1–4 | thấp | 57.420 | 13.080 | 22,8% |
| Thu nhập | 5–7 | trung bình | 100.414 | 14.975 | 14,9% |
| Thu nhập | 8 | cao | 71.640 | 7.042 | 9,8% |
| Học vấn | 1–4 | không đại học | 74.805 | 14.558 | 19,5% |
| Học vấn | 5 | một phần đại học | 66.444 | 10.311 | 15,5% |
| Học vấn | 6 | đại học trở lên | 88.225 | 10.228 | 11,6% |
| Giới | 0 | nữ | 128.715 | 18.345 | 14,3% |
| Giới | 1 | nam | 100.759 | 16.752 | 16,6% |

Ghi chú về cỡ mẫu. Nhóm tuổi 18–34 chỉ có 532 ca dương trên toàn bộ dữ liệu. Với 5 fold, mỗi fold test chỉ khoảng 106 ca dương ở nhóm này, nên không đủ để đánh giá calibration trong từng fold. Quy tắc báo cáo ở mục 7.3.

---

## 3. Chia dữ liệu

- Nhóm chia: chữ ký đặc trưng (21 cột, sau dedup). Mọi dòng có cùng chữ ký nằm cùng một phía của mọi ranh giới chia.
- Chia ngoài: `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)`, phân tầng theo nhãn. Lặp với seed ∈ {3, 4, 5} (v1.1; seed 0 đã bị đọc test trong smoke run). Tổng 15 lần (5 fold × 3 seed).
- Chia trong (tuning và early stopping): trong train của mỗi fold, một lần `StratifiedGroupKFold(n_splits=5)` lấy fold đầu làm validation nội bộ (khoảng 20% train). Validation nội bộ cũng nằm theo nhóm chữ ký. Không có cross-validation trong.
- Tập test của fold chỉ được đọc một lần, sau khi cấu hình đã đóng băng (mục 5.4).

Test bắt buộc: mọi chữ ký nằm trọn trong một fold; không có chữ ký nào xuất hiện ở cả train và test của cùng một fold.

---

## 4. Mô hình

### 4.1 Mô hình đề xuất: ORDCAL (tên tạm)

ORDCAL là mạng cộng tính có cấu trúc thứ bậc, huấn luyện từ đầu với hàm mục tiêu có hạng phạt hiệu chỉnh theo nhóm.

**(a) Mã hóa đầu vào**

- Biến thứ bậc: GenHlth (1–5), Age (1–13), Education (1–6), Income (1–8). Mã hóa tích lũy (thermometer): một biến có K mức được biểu diễn bằng K−1 bit, bit thứ k bằng 1 nếu x ≥ k+1. Ví dụ với GenHlth, giá trị 3 thành (1, 1, 0, 0).
- Biến nhị phân (HighBP, HighChol, CholCheck, Smoker, Stroke, HeartDiseaseorAttack, PhysActivity, Fruits, Veggies, HvyAlcoholConsump, AnyHealthcare, NoDocbcCost, DiffWalk, Sex): giữ nguyên 0/1.
- Biến số: BMI, MentHlth, PhysHlth. Chuẩn hóa z-score bằng thống kê của train fold. Không xử lý như thứ bậc.

**(b) Kiến trúc**

- Hàm riêng từng đặc trưng: với mỗi đặc trưng j, một MLP nhỏ f_j nhận vector mã hóa của j. Cấu trúc: đầu vào → 16 đơn vị ẩn (GELU) → 1 đầu ra.
- Tương tác có chọn trước: bốn cặp, cố định trong protocol: (Age, GenHlth), (Age, Income), (Education, Income), (BMI, Age). Mỗi cặp có một MLP nhỏ g_p nhận nối hai vector mã hóa, cấu trúc 16 đơn vị ẩn (GELU) → 1 đầu ra. Không thêm cặp nào sau khi thấy kết quả.
- Logit: z(x) = b + Σ_j f_j(x_j) + Σ_p g_p(x_a, x_b). Xác suất p = σ(z).

Số tham số khoảng vài nghìn. Chạy được trên CPU, GPU không bắt buộc.

**(c) Hàm mục tiêu**

L = BCE(p, y) + λ · G(p, y; batch), với G = (hạng phạt đã hiệu chỉnh bias) / N, N là số dòng trong batch (v1.1, v1.2).

BCE là binary cross-entropy trung bình trên batch.

G là hạng phạt hiệu chỉnh theo nhóm, tính trên batch:

- Nhóm ô (cell): giao của income_group × education_group × age_group, 3 × 3 × 5 = 45 ô. Chỉ tính ô có ít nhất 50 dòng trong batch.
- Làm mượt theo xác suất: chia [0, 1] thành B = 10 bin đều. Với mỗi dòng i, trọng số kernel tam giác k_b(p_i) theo bin b.
- Với mỗi ô c và bin b: r_{c,b} = Σ_{i∈c} k_b(p_i)·(y_i − p_i), n_{c,b} = Σ_{i∈c} k_b(p_i) và v_{c,b} = Σ_{i∈c} k_b(p_i)²·p_i(1 − p_i). Hạng phạt là Σ_{c,b} (r_{c,b}² − v_{c,b}) / (n_{c,b} + ε), với ε = 1, rồi chia cho N để cùng thang với BCE (v1.1). Trừ v_{c,b} là phương sai của r_{c,b} khi y_i ~ Bernoulli(p_i), nên hạng phạt không chệch: kỳ vọng bằng 0 khi p được hiệu chỉnh (v1.2).

Đây là dạng khả vi, không chệch của smooth ECE theo ô. Chi tiết này phải được kiểm chứng bằng test đơn vị (mục 9): với p cố định và y ngẫu nhiên đúng p, hạng phạt có kỳ vọng gần 0.

Ghi rõ rủi ro: batch 4096 làm số dòng mỗi ô nhỏ. Ô có ít dòng cho ước lượng nhiễu. Đây là lý do có ngưỡng 50 dòng và trung bình theo nhiều batch. Prototype phải đo độ nhiễu của hạng phạt.

**(d) Ablation của ORDCAL (không tune lại, chỉ đổi một thành phần và refit với cùng siêu tham số):**

- ORDCAL-noPen: λ = 0.
- ORDCAL-noOrd: thay thermometer bằng số thứ hạng chuẩn hóa.
- ORDCAL-noInt: bỏ các hạng g_p.

### 4.2 Baseline

| Mã | Mô hình | Ghi chú |
|---|---|---|
| LR | Logistic regression, chuẩn hóa z-score trong pipeline | Không tương tác. Tham chiếu tuyến tính. |
| LGBM | LightGBM | Tune trong mục 5. |
| XGB | XGBoost | Tune trong mục 5. |
| CAT | CatBoost | Tune trong mục 5. Thư viện có trong `.venv`. |

Mỗi baseline (LR, LGBM, XGB, CAT) được đánh giá ở ba trạng thái: raw, isotonic toàn cục, isotonic theo ô (mục 6.2). Trong bảng chính, mỗi baseline dùng trạng thái được chọn trên validation nội bộ (mục 6.3). Bảng phụ liệt kê đủ ba trạng thái.

Không dùng LightGBM mặc định làm baseline.

---

## 5. Tuning và huấn luyện

### 5.1 Ngân sách và phương pháp

- Random search, **30 cấu hình** cho mọi mô hình có siêu tham số (LGBM, XGB, CAT, ORDCAL). LR không tune (chỉ C trong {0,01; 0,1; 1; 10}, chọn theo log-loss validation).
- Cùng seed tìm kiếm cho mọi mô hình trong một fold và seed.
- Mỗi cấu hình được đánh giá trên validation nội bộ (mục 3), không dùng cross-validation trong, để giữ chi phí trong ngân sách của GPU và CPU. Chi phí này phải được đo trong prototype (mục 11).

### 5.2 Không gian tìm kiếm

| Mô hình | Siêu tham số |
|---|---|
| LGBM | num_leaves ∈ [15, 255] log; learning_rate ∈ [0,01; 0,2] log; min_child_samples ∈ [20, 200]; feature_fraction ∈ [0,5; 1]; reg_lambda ∈ [1e-3; 10] log; số vòng: early stopping trên validation nội bộ, tối đa 2000 |
| XGB | max_depth ∈ [3, 10]; learning_rate ∈ [0,01; 0,2] log; min_child_weight ∈ [1, 10]; subsample ∈ [0,5; 1]; colsample_bytree ∈ [0,5; 1]; reg_lambda ∈ [1e-3; 10] log; số vòng: early stopping, tối đa 2000 |
| CAT | depth ∈ [4, 10]; learning_rate ∈ [0,01; 0,2] log; l2_leaf_reg ∈ [1; 10]; số vòng: early stopping, tối đa 2000 |
| ORDCAL | hidden ∈ {8, 16, 32} (cho f_j và g_p); learning rate ∈ [7·10⁻⁴; 1e-2] log (v1.2; v1.1 có 1e-4); weight decay ∈ [1e-6; 1e-3] log; batch ∈ {4096} (v1.2; v1.1 có {1024, 4096}); λ ∈ {0; 0,1; 1} (v1.2; v1.1 có thêm 10); epoch tối đa 200, early stopping theo log-loss validation (patience 10) |

Lưu ý: early stopping của ORDCAL dùng log-loss validation, không dùng chỉ số calibration. Điều này để hạng phạt không tự quyết định khi nào dừng.

### 5.3 Quy tắc chọn cấu hình (áp dụng như nhau cho mọi mô hình)

Trên validation nội bộ, chọn cấu hình theo hai bước:

1. Giữ các cấu hình có AUROC validation không thấp hơn AUROC tốt nhất của mô hình đó quá 0,005.
2. Trong các cấu hình còn lại, chọn cấu hình có **ECE theo nhóm xấu nhất** thấp nhất (định nghĩa ở mục 7.1), trên validation nội bộ.

Với baseline, bước 2 cũng áp dụng cho lựa chọn hậu kỳ (mục 6.3). Quy tắc này không dùng test.

Nếu hai cấu hình có cùng ECE nhóm xấu nhất (sai khác dưới 0,001), chọn cấu hình có log-loss validation thấp hơn.

**v1.3 — không đổi rule.** Rule này giữ nguyên văn cho phân tích chính, dù trên validation nó suy biến thành log-loss (15/15 fold; xem `docs/CHOT_HUONG_A.md` mục 1). Đổi rule sau khi đã thấy validation sẽ làm mất giá trị tiền đăng ký. Phân tích độ nhạy (tie tolerance 0; tie-break GECE trước log-loss) chỉ báo cáo ở phần phụ, không dùng để kết luận.

### 5.4 Đóng băng và refit

Đóng băng gồm ba bước, theo thứ tự:

1. **Chọn trên validation.** Sweep validation (không đọc test) sinh `results/validation_only/*_search.csv` và `*.json`. `scripts/freeze_selection.py` áp lại rule mục 5.3, kiểm tra khớp với candidate đã ghi, rồi ghi `results/selection/<model>_s<seed>_f<fold>.json` kèm `protocol_sha256` và `code_sha256`.
2. **Refit cấu hình đã đóng băng.** Official run **không chạy lại tìm kiếm**. Với mỗi fold, nó đọc bản đóng băng, refit đúng cấu hình đó trên train của fold (80%), fit calibrator và ngưỡng trên validation nội bộ như cũ, rồi ghi bản ghi dùng-để-chạy vào `results/selection_used/`.
3. **Đọc test một lần.** Trước khi gọi `predict_test`, official run kiểm tra `model`, `seed`, `fold`, `params`, `protocol_sha256`, `code_sha256` khớp bản đóng băng. Lệch ở bất kỳ trường nào thì dừng, không đọc test. `results/selection/` không được ghi đè.

Số liệu công bố lấy từ lần refit này, không lấy từ sweep. Sweep chỉ dùng để chọn cấu hình.

---

## 6. Hiệu chỉnh

### 6.1 Cho ORDCAL

ORDCAL không dùng calibrator hậu kỳ. Hiệu chỉnh đến từ hạng phạt trong hàm mục tiêu. Báo cáo raw.

### 6.2 Cho baseline (hậu kỳ)

Trên validation nội bộ, fit ba trạng thái và đánh giá từng trạng thái bằng quy tắc mục 5.3:

- raw
- isotonic toàn cục
- isotonic theo từng ô nhóm (cùng định nghĩa ô như mục 4.1c). Ô có dưới 500 dòng trong validation nội bộ được gộp về cấp nhóm thu nhập × học vấn, sau đó về toàn cục.

Calibrator chỉ fit trên validation nội bộ, không fit trên test.

### 6.3 Trạng thái được chọn

Trạng thái (raw, isotonic toàn cục, isotonic theo ô) được chọn bằng quy tắc mục 5.3 trên validation nội bộ, cùng ngân sách. Bảng phụ báo cáo cả ba trạng thái của mọi baseline, để người đọc thấy hiệu chỉnh hậu kỳ theo nhóm có giúp hay không.

---

## 7. Chỉ số và endpoint

### 7.1 Định nghĩa

- **ECE theo nhóm:** chia [0, 1] thành 10 bin đều. ECE_g = Σ_b (n_b / n_g) · |ȳ_b − p̄_b| trên các dòng của nhóm g.
- **ECE nhóm xấu nhất (GECE):** max_g ECE_g, lấy trên các nhóm đủ điều kiện (mục 7.3) thuộc ba nhóm chính: thu nhập, học vấn, tuổi.
- **AUROC, AUPRC, Brier:** toàn cục và theo nhóm.
- **Slope và intercept hiệu chỉnh:** hồi quy logistic của y theo logit(p), toàn cục và theo nhóm.
- **O/E:** tổng quan sát chia tổng dự đoán, toàn cục và theo nhóm.
- **Sensitivity, specificity, PPV, NPV tại ngưỡng cố định:** ngưỡng chọn trên validation nội bộ cho sensitivity 0,80 và 0,90. Chỉ báo cáo phụ.
- **Net benefit (DCA):** tại ngưỡng 10% đến 20%, báo cáo phụ.

### 7.2 Endpoint

| Mã | Vai trò | Định nghĩa | Tiêu chí đạt |
|---|---|---|---|
| **E2** | **Chính** | GECE của ORDCAL trên OOF gộp so với GECE của baseline tốt nhất (cùng chỉ số, baseline chọn theo mục 6.3) | Hiệu GECE(ORDCAL) − GECE(baseline tốt nhất) < 0 với CI 95% bootstrap không chứa 0 |
| E1 | Phụ, không kém | AUROC OOF của ORDCAL trừ AUROC OOF của LGBM đã tune | Cận dưới CI 95% > −0,005 |
| E3 | Phụ, lâm sàng | Net benefit trung bình tại ngưỡng 10–20% của ORDCAL trừ của LGBM | Cận dưới CI 95% > 0 (không kém hơn). Chỉ báo cáo, không quyết định |

Kết luận paper phụ thuộc vào E2 và E1. Nếu E2 không đạt, paper báo cáo kết quả âm. Không đổi endpoint sau khi có kết quả.

### 7.2.1 Endpoint benchmark (v1.3)

Ba endpoint dưới đây là đóng góp của paper hướng A. Chúng được tính trên OOF gộp của từng seed, có CI 95% bootstrap paired, và báo cáo cho cả ba seed.

| Mã | Định nghĩa | Cách báo cáo |
|---|---|---|
| **B1** | AUROC của LightGBM cố định (không tune) khi không dedup trừ khi dedup exact, với cùng chia theo chữ ký | Chênh lệch điểm và CI; kỳ vọng dương, cỡ ~0,014 |
| **B2** | GECE trên test của baseline ở ba trạng thái (raw, isotonic_global, isotonic_cell), so với GECE của ORDCAL raw | Bảng đủ ba trạng thái; kết luận "hậu kỳ không kém hơn hạng phạt trong lúc train" nếu đúng |
| **B3** | Danh sách nhóm đủ điều kiện 200 dương + 200 âm; nhóm không đủ chỉ báo slope/intercept | Bảng nhóm kèm cỡ mẫu; nêu rõ nhóm không kết luận được |

B1 dùng mô hình cố định để đo ảnh hưởng của lựa chọn đánh giá, không phải để so mô hình. B2 và B3 dùng predictions test của official run. Không thêm endpoint sau khi đọc test.

### 7.3 Quy tắc cỡ nhóm

- Trên OOF gộp của một seed (229.474 dòng, mỗi dòng dự đoán đúng một lần): báo cáo tất cả nhóm, và tính ECE đầy đủ cho nhóm có ít nhất 200 ca dương và 200 ca âm (theo khuyến nghị về calibration của Van Calster và cộng sự, 2019).
- Nhóm chưa đủ ngưỡng: chỉ báo cáo intercept và slope (weak calibration), kèm cảnh báo.
- Trên từng fold test: báo cáo AUROC, Brier và O/E. Không tính ECE nhóm trên từng fold, vì nhóm nhỏ làm ECE rất nhiễu. Điểm vận hành tại ngưỡng sensitivity 0,80 và 0,90 được phép báo cáo ở phần phụ (v1.3).
- Theo bảng mục 2.1, ô tuổi 18–34 không đủ ca dương trong từng fold, nên chỉ báo cáo ở cấp OOF gộp.

Nhóm giới (Sex) là nhóm phụ theo `groups.yaml`, báo cáo để kiểm tra, không nằm trong GECE chính.

### 7.4 Đo độ tin cậy

- Bootstrap theo dòng trên OOF gộp của mỗi seed, 2.000 lần, cùng chỉ số mẫu cho mọi mô hình (để so sánh cặp).
- Với E2 và E1: một quyết định đạt khi thỏa tiêu chí **ở cả ba seed** và CI 95% của mỗi seed thỏa tiêu chí. Không lấy trung bình ba seed để quyết định.

Lý do: ba seed quá ít để kiểm định Wilcoxon có ý nghĩa, nên quyết định dựa trên bootstrap và tính nhất quán giữa các seed.

---

## 8. So sánh và báo cáo

- Mọi số báo cáo: giá trị trung bình trên ba seed, kèm độ lệch chuẩn giữa seed, và CI 95% bootstrap của OOF gộp từng seed.
- Bảng chính (v1.3): LR, LGBM, XGB, CAT ở **cả ba trạng thái hiệu chỉnh** (raw, isotonic_global, isotonic_cell), và ORDCAL raw. Cột `selected` đánh dấu trạng thái theo rule mục 6.3; các trạng thái còn lại vẫn báo cáo đầy đủ.
- Bảng chính thứ hai: leakage audit theo mục 7.2.1 (B1).
- Bảng phụ: ablation ORDCAL (noPen, noOrd, noInt); cỡ nhóm và số ca dương mỗi nhóm; E1–E3 kể cả khi fail; phân tích độ nhạy của rule chọn.
- Không so với bài khác trong bảng chính. Nêu ở phần thảo luận với điều kiện giao thức khác nhau.
- Manifest ghi thời gian huấn luyện, số tham số, phiên bản package, CPU/GPU và hash protocol/code.

---

## 9. Kiểm tra bắt buộc

Các test này phải pass trước khi chạy đánh giá chính thức.

| Test | Kiểm tra |
|---|---|
| `test_dedup_counts` | 229.474 dòng và 35.097 dương sau dedup |
| `test_group_split` | Mọi chữ ký nằm trọn trong một fold, không rò ở ranh giới train và test |
| `test_no_test_in_fit` | Thay X_test bằng nhiễu không làm thay đổi scaler, ngưỡng, calibrator, trọng số ORDCAL |
| `test_inner_split` | Validation nội bộ là tập con của train fold, không giao test |
| `test_penalty_zero_when_calibrated` | Với p cố định và y lấy ngẫu nhiên theo p, hạng phạt trung bình gần 0 |
| `test_penalty_increases_with_miscalibration` | Hạng phạt tăng khi p bị lệch có chủ đích so với y |
| `test_thermometer_encoding` | Mã hóa đúng với ví dụ GenHlth = 3 → (1, 1, 0, 0) |
| `test_seed_reproducible` | Cùng cấu hình và seed cho cùng dự đoán |
| `test_metrics_known_answer` | ECE, GECE, slope, O/E trên dữ liệu nhỏ có đáp án tay |
| `test_leakage_audit` | Hai biến thể dedup none và dedup exact cho AUROC khác nhau; ghi lại mức chênh lệch |
| `test_frozen_uses_exact_params` | `fit_frozen` dùng đúng params đã đóng băng, không chọn lại |
| `test_grid_aborts_on_freeze_mismatch` | Lệch hash hoặc params so với bản đóng băng thì dừng trước khi đọc test |
| `test_freeze_files_not_overwritten` | Official run không được ghi đè `results/selection/` |

Kiểm toán rò rỉ (bắt buộc, báo cáo kèm kết quả): LGBM với dedup none và dedup exact; LGBM với chia ngẫu nhiên không theo chữ ký và chia theo chữ ký. `test_no_test_in_fit` phải thay test rows bằng nhiễu và kiểm selection record cùng validation metrics không đổi (v1.3).

---

## 10. Quy tắc tránh chọn lọc

- Không đọc test khi chưa đóng băng cấu hình (mục 5.4).
- Official run chỉ chạy ở chế độ frozen refit; không chạy lại tìm kiếm sau khi đã đóng băng (mục 5.4, v1.3).
- Không đổi selection rule sau khi đã xem validation; chỉ báo cáo phân tích độ nhạy (mục 5.3, v1.3).
- Prototype (mục 11) chỉ được đọc validation nội bộ, không đọc test. Nếu prototype đọc test, fold đó bị đánh dấu "đã dùng" và không được báo cáo trong kết quả chính.
- Không thêm baseline, nhóm con, endpoint hay chỉ số sau khi thấy kết quả. Thêm được, nhưng ghi là phân tích khám phá, không dùng để kết luận.
- Không đổi ngưỡng nhóm (mục 2.1), số bin ECE (10), kích thước ô tối thiểu (50 trong batch, 500 trong validation) sau khi thấy kết quả.
- Không dùng SMOTE, ROS, RUS hoặc bất kỳ resampling nào trước khi chia.

---

## 11. Prototype trước khi chạy đủ

**Lịch sử (v1.3).** Mục này đã hoàn thành: prototype fold 0 seed 0 chạy 2026-12-03, kết quả ở `results/prototype/fold0_seed0.json`; đây là bằng chứng ngân sách, không nằm trong pipeline paper. Không chạy lại trừ khi mở lại thiết kế mô hình.

Thứ tự bắt buộc (chỉ áp dụng nếu mở lại thiết kế):

1. Cài và kiểm tra môi trường (`.venv`): torch, lightgbm, xgboost, catboost. Ghi phiên bản.
2. Viết các test ở mục 9. Chạy đến khi pass.
3. Prototype một fold (fold 0, seed 0), chỉ trên validation nội bộ. Đo: thời gian một lần huấn luyện mỗi mô hình, độ ổn định của hạng phạt ở batch 4096, số dòng trung bình mỗi ô trong batch, bộ nhớ.
4. Nếu thời gian ước tính vượt ngân sách (tổng quá khoảng 24 giờ máy cho đủ 15 lần chạy), giảm số cấu hình hoặc tăng phiên bản protocol. Ghi trong mục 12 trước khi chạy đủ.
5. Sau khi prototype xong và được duyệt, chạy đủ 5 fold × 3 seed.

Các điều kiện dừng prototype: nếu hạng phạt không ổn định (phương sai giữa các batch cao hơn BCE), hoặc nếu ORDCAL không hội tụ trên validation, dừng và sửa mô hình trên validation nội bộ. Ghi lại quyết định và phiên bản.

---

## 12. Việc cần người dùng xác nhận

1. **Nhãn dương:** bản nhị phân (`Diabetes_binary`) hay bản ba lớp (cần tải thêm). Protocol này dùng bản nhị phân. **Đã đóng (2026-12-04):** định nghĩa 1 = đái tháo đường hoặc tiền đái tháo đường, 0 = không; xác nhận bằng `dataset/variables.csv` dòng 3 và `dataset/metadata.json` (UCI ID 891, DOI 10.24432/C53919). Không đổi giá trị nào trong protocol.
2. **Ngân sách tuning 30 cấu hình và validation nội bộ 20%:** có chấp nhận, hay cần giảm để chạy trên GTX 1650 không.
3. **Ngưỡng ECE nhóm xấu nhất (200 dương và 200 âm):** có chấp nhận, vì nhiều nhóm tuổi chỉ đạt ngưỡng ở cấp OOF gộp.
4. **Xóa code cũ:** việc refactor (xóa TabPFN ensemble, conformal, blend M4, tập test cũ) là thao tác không thể hoàn tác. Tôi không xóa gì cho đến khi bạn duyệt danh sách cụ thể. Danh sách đề xuất: `src/diabetes/models/tabpfn_ensemble.py`, phần conformal, phần blend M4, `scripts/benchmark_tfm.py`, `configs/models/tabpfn_ensemble.yaml`, các test liên quan đến calibration theo fold cũ. Chỉ xóa sau khi bạn xác nhận.
5. **Refit sau tuning (gap A):** đề xuất mọi mô hình fit trên 80% train fold (phần còn lại là validation nội bộ), không refit trên 100%. Chọn phương án này hay phương án khác.
6. **Baseline so sánh cho E2 (gap B):** đề xuất dùng baseline có GECE validation nội bộ thấp nhất (sau khi chọn trạng thái hiệu chỉnh), cố định trước khi đọc test. Không chọn theo GECE OOF vì sẽ dùng test để chọn.

Chi tiết refactor theo từng file: `docs/ke_hoach_refactor.md`.

### Lịch sử phiên bản

| Phiên bản | Ngày | Thay đổi |
|---|---|---|
| v1.0 | (điền khi duyệt) | Bản đầu, chưa chạy đánh giá chính thức |
| v1.0 (sửa nháp) | (chưa duyệt) | Mục 4.2 và 8: làm rõ mọi baseline có ba trạng thái hiệu chỉnh; thêm việc 5, 6 ở mục 12 |
| v1.1 | (chờ duyệt) | (1) Seed {0,1,2} → {3,4,5}: seed 0 đã bị đọc test trong smoke run, nên không còn sạch. (2) Hạng phạt chia cho N (số dòng batch) để không lấn át BCE khi λ ∈ {0,1; 1; 10}. Sửa §3, §4.1c, §9 (test tương ứng). Chưa kiểm chứng ORDCAL hội tụ sau thay đổi; cần chạy lại prototype (§11) trên validation. |
| v1.2 | 2026-12-03 | Lý do (số liệu trên validation, fold 0 seed 3, chẩn đoán trong `results/diagnosis/`): (1) Hạng phạt v1.1 không chệch: khi p được hiệu chỉnh, kỳ vọng hạng phạt là 0,0036 ở batch 4096 và 0,0012 ở batch 1024, cùng cỡ với giá trị đo được; test §9 `test_penalty_zero_when_calibrated` đã fail, và bản trong repo trước đó đã đổi test sang kiểm tra tổng dư để qua. Sửa: trừ phương sai v_{c,b} trong công thức (§4.1c), khôi phục test đúng theo §9. Sau sửa, kỳ vọng là −0,0001 (batch 4096). (2) Batch 1024: chỉ 15% dòng nằm trong ô có ≥ 50 dòng, trung bình 2,6 ô hợp lệ mỗi batch, nên hạng phạt gần như tắt; GECE ở batch này không có xu hướng theo λ (0,0082 đến 0,0088, sau sửa). Batch 4096 có 87% dòng trong ô hợp lệ, 28,7 ô mỗi batch. Vì vậy bỏ batch 1024 khỏi không gian tìm kiếm. (3) Phương sai hạng phạt giữa các batch nhỏ hơn 0,3% phương sai BCE ở cả hai batch, nên nhiễu theo batch không phải nguyên nhân. (4) λ = 10 làm GECE xấu nhất (0,0085 so với 0,0071 khi λ = 0, batch 4096, sau sửa) và log-loss kém hơn; giữ miền λ để không đổi thêm nhiều thứ cùng lúc. (5) Hai lượt 200 epoch (s3 f3, s5 f3) có log-loss validation đi ngang ở cuối (trung bình epoch 180–200 thấp hơn trung bình epoch 160–180 chỉ 1–4·10⁻⁵), nhưng vẫn chạm trần do learning rate nhỏ. (6) Sweep v1.2 trên fold 0 seed 3 với learning rate ≥ 1·10⁻⁴: 6 trong 30 ứng viên chạm trần 200 epoch (best_iteration 199–200), và cả 6 có learning rate ≤ 2,2·10⁻⁴. Các ứng viên có learning rate ≥ 2,6·10⁻⁴ đều dừng trước 200 epoch (best_iteration lớn nhất 186). Cận dưới learning rate đổi thành 3·10⁻⁴ để không còn lượt nào chạm trần (bước 4 của mục tiêu). Cấu hình được chọn trên fold 0 seed 3 với miền cũ đã hội tụ ở epoch 59; việc đổi miền là để mọi ứng viên đều hội tụ. Bằng chứng: `results/diagnosis/v12_lr1e-4_partial/`. (7) Sweep v1.2 với λ ∈ {0; 0,1; 1; 10} và learning rate ≥ 3·10⁻⁴: 5 trong 55 ứng viên có λ = 10 chạm trần, và không có ứng viên λ = 10 nào được chọn trên 5 cặp seed 3. Trên cùng 5 cặp, GECE validation trung bình là 0,0114 với λ = 10, so với 0,0104 đến 0,0109 với λ ∈ {0; 0,1; 1}; log-loss cũng xấu nhất. λ ∈ {0; 0,1; 1} không có lượt nào chạm trần (0 trong 115 ứng viên). Bỏ λ = 10 khỏi miền. Mọi cặp được chạy lại với miền mới, vì đổi miền đổi chuỗi lấy mẫu. Bằng chứng: `results/diagnosis/v12_lr3e-4_lam10_partial/`. (8) Sweep v1.2 với λ ∈ {0; 0,1; 1} và learning rate ≥ 3·10⁻⁴ vẫn có 1–2 ứng viên mỗi cặp chạm trần. Tất cả đều có hidden = 8 và learning rate từ 3,3·10⁻⁴ đến 5,4·10⁻⁴, và cùng một cấu hình xuất hiện ở mọi fold của cùng seed (ứng viên được lấy mẫu theo seed). Trên 5 cặp seed 3: 0 trong 125 ứng viên có learning rate ≥ 7·10⁻⁴ chạm trần (best lớn nhất 142); 6 trong 40 ứng viên có learning rate trong [3·10⁻⁴; 7·10⁻⁴) chạm trần. Cận dưới learning rate đổi thành 7·10⁻⁴. Mọi cặp được chạy lại với miền mới. Bằng chứng: `results/diagnosis/v12_lr3e-4_lam1_partial/`. |
| v1.3 | 2026-12-03 | Chốt hướng paper benchmark + kết quả âm sau khi validation cho thấy hạng phạt không hoạt động (penalty ≈ 0,02% BCE; λ=0 được chọn 6/15 fold) và selection rule suy biến thành log-loss (15/15 fold). Thay đổi: (1) thêm §5.4 frozen refit — official run chỉ refit cấu hình đã đóng băng, có guard hash, không re-tune; (2) thêm §7.2.1 endpoint B1–B3; (3) §8 báo cáo cả ba trạng thái; (4) §9 thêm test frozen/mismatch và siết `test_no_test_in_fit`; (5) giữ nguyên rule chọn và không gian tìm kiếm. Bằng chứng: `docs/CHOT_HUONG_A.md`, `results/diagnosis/`. |
