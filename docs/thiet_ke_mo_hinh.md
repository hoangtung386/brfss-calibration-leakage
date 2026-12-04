# Thiết kế mô hình, điểm mới và contribution

> **OBSOLETE — KHÔNG DÙNG (2026-12-03).** Tài liệu này mô tả thiết kế TabPFN ensemble/blend/conformal đã bị loại. Thiết kế hiện hành: `docs/CHOT_HUONG_A.md` và `docs/protocol.md` v1.3. Giữ file này chỉ để tra cứu lịch sử; mọi câu trong đây không có hiệu lực.

Tài liệu này dựa trên `docs/huong_nghien_cuu_domain_gap.md`. Đây là bản thiết kế, chưa có mã và chưa có kết quả. Các quyết định còn chờ người dùng được đánh dấu **[chờ chốt]**.

---

## 1. Mục tiêu của paper

Dự đoán nguy cơ đái tháo đường (nhãn `Diabetes_binary`) trên BRFSS 2015 theo một giao thức đánh giá sạch, và đo xem một tabular foundation model (TFM) ensemble có đáng dùng hơn GBDT đã tune hay không, cả về discrimination, calibration, lợi ích quyết định và công bằng theo nhóm.

Paper không hứa vượt AUROC SOTA. Mốc sạch trên dữ liệu này khoảng 0,82 đến 0,83, và chênh lệch giữa các mô hình sạch thường nằm trong khoảng tin cậy.

---

## 2. Bài toán và dữ liệu đầu vào

| Mục | Quyết định | Trạng thái |
|---|---|---|
| Đầu vào | 21 đặc trưng trong `dataset/original.csv`, bỏ `ID` | Đã chốt |
| Nhãn dương | Bản binary: `Diabetes_binary = 1` (theo `variables.csv` gồm cả tiền đái tháo đường) | **[chờ chốt]** Nếu chỉ dùng đái tháo đường, cần bản 3 lớp để tách 4.631 ca tiền đái tháo đường đang nằm ở nhãn 0 |
| Làm sạch | Dedup exact theo đặc trưng và nhãn trước khi chia, còn 229.474 dòng | **[chờ chốt]** |
| Chia ngoài | StratifiedGroupKFold, nhóm là chữ ký đặc trưng, 5 fold, 3 đến 5 seed | Đề xuất |
| Kiểm toán | Giữ bản không dedup để đo mức thổi phồng do trùng lặp | Đề xuất |

Không có giá trị thiếu, nên không cần bước imputation. Không dùng chủng tộc, xét nghiệm hay mốc thời gian vì dataset không có.

---

## 3. Thiết kế mô hình chính: TFM ensemble có calibration

### 3.1 Ý tưởng

TabPFN (v2 hoặc v2.5, chờ chốt) là mô hình đã pretrain trên dữ liệu tổng hợp. Khi dùng, nó nhận một tập ngữ cảnh có nhãn và dự đoán cho các dòng mới trong một lần forward, không cập nhật trọng số. Giới hạn ngữ cảnh làm một mô hình đơn không nhận hết 183.000 dòng train trong mỗi fold. Vì vậy thiết kế là ensemble nhiều ngữ cảnh.

### 3.2 Luồng trong một fold

```
Tập fit của fold (~183.000 dòng)
  └─ chia phân tầng theo nhãn thành K phần rời nhau, mỗi phần <= 10.000 dòng
        ├─ ngữ cảnh 1 ──> TabPFN (đóng băng) ──> logit cho calibration và test
        ├─ ...
        └─ ngữ cảnh K ──> TabPFN (đóng băng) ──> logit cho calibration và test
  Trung bình logit qua K ngữ cảnh
  Platt calibrator fit trên tập calibration (20% holdout trong fit)
  Ngưỡng cố định fit trên tập calibration
  Đánh giá một lần trên tập test của fold
```

### 3.3 Các quyết định thiết kế và lý do

| Quyết định | Lựa chọn | Lý do | Phương án thay thế |
|---|---|---|---|
| Cách chia ngữ cảnh | K phần rời nhau, phân tầng theo nhãn | Mỗi dòng train được dùng đúng một lần trong fold. Mỗi ngữ cảnh có tỷ lệ dương giống nhau. | Lấy mẫu có hoàn lại. Dễ lặp dòng giữa các ngữ cảnh và khó đọc. |
| Kích thước ngữ cảnh | Tối đa 10.000 dòng (TabPFN v2) | Giới hạn của v2. Nếu chọn v2.5, có thể dùng 50.000 dòng và K nhỏ hơn. | Dùng v2.5 để giảm K. Phụ thuộc giấy phép (mục 6). |
| Gộp K dự đoán | Trung bình logit | Ổn định hơn trung bình xác suất khi xác suất sát 0 hoặc 1. | Trung bình xác suất. |
| Fine-tune | Không | Tanna 2026: SFT làm ECE của TabICL tăng từ 0,0219 lên 0,0768. | Không có phương án thay thế trong thiết kế chính. |
| Calibration | Platt trên logit gộp, tập calibration 20% trong fit | Dùng cùng quy trình cho mọi mô hình. Cross-fitting cần chạy TFM 5 lần mỗi fold, tốn gấp 5 chi phí. | Isotonic làm sensitivity. Cross-fitting làm sensitivity nếu đủ ngân sách. |
| Đặc trưng | Giữ nguyên 21 đặc trưng, không one-hot | TabPFN tự xử lý kiểu dữ liệu. Các biến thứ bậc giữ dạng số thứ tự. | Không cần chọn đặc trưng. |

**Thay đổi so với đề xuất trước:** tài liệu trước đề xuất cross-fitting 5 fold để calibrator. Thiết kế này dùng holdout 20% cho mọi mô hình để giữ chi phí TFM trong ngân sách. Cần đo chi phí trước khi quyết định lại (mục 7).

### 3.4 Siêu tham số

Chỉ có K và kích thước ngữ cảnh là tham số được điều chỉnh, và chỉ điều chỉnh trên tập calibration. Phạm vi thử: K trong {1, 2, 4, 8, 16, 18}, kích thước ngữ cảnh trong {2.000, 5.000, 10.000}. Đây cũng là nguồn cho learning curve (F9).

---

## 4. Baseline và cách đối chiếu

Mọi baseline chạy trên cùng fold, cùng seed, cùng bước calibration và cùng ngân sách tuning.

| Mô hình | Vai trò | Tuning |
|---|---|---|
| Logistic Regression | Tham chiếu tuyến tính, có chuẩn hóa trong pipeline | Giá trị C, 50 cấu hình |
| LightGBM | Baseline GBDT chính | 50 cấu hình trong inner CV |
| CatBoost | Baseline GBDT thứ hai (Nugraha 2026 dùng) | 50 cấu hình |
| XGBoost | Baseline thứ ba | 50 cấu hình |
| LightGBM đơn điệu | Ablation cho D | Như LightGBM, thêm ràng buộc |
| TabPFN đơn (một ngữ cảnh 10.000 dòng) | Ablation cho ensemble | Không tuning |

LightGBM mặc định không dùng làm baseline. Mọi baseline có cùng ngân sách tuning với TFM, tức là số lần đánh giá nằm trong inner CV và không nhìn tập test.

---

## 5. Điểm mới và contribution

### 5.1 Điểm mới cần nói rõ

Thành phần mô hình (TabPFN ensemble, Platt) không mới. Điểm mới nằm ở bằng chứng và giao thức:

1. Trên BRFSS 2015 với 229.474 dòng, không có bài nào trong 26 file đánh giá TFM với giao thức sạch.
2. Không có bài nào đo calibration và net benefit theo nhóm thu nhập và học vấn với CI.
3. Không có bài nào đo mức thổi phồng AUROC do trùng lặp và rò rỉ trên cùng một dataset, cùng mô hình.
4. Không có bài nào so TFM với GBDT đã tune cùng ngân sách và báo cáo chi phí phần cứng.

### 5.2 Bốn contribution

| Mã | Contribution | Bằng chứng trong paper | Kết quả âm vẫn có giá trị |
|---|---|---|---|
| C1 | Giao thức sạch cho BRFSS 2015: dedup exact, group split theo chữ ký đặc trưng, calibration trong fold | T1, T10, F1, F12 | Có. Đây là phần kiểm toán có thể tái tạo. |
| C2 | Đánh giá TFM ensemble ở quy mô 230.000 dòng so với GBDT đã tune | T3, T7, F3, F9, F10 | Có. Kết quả hòa vẫn cho biết TFM không cần thiết ở quy mô này. |
| C3 | Audit calibration và net benefit theo thu nhập và học vấn, có CI | T6, F6, F7, F5 | Có. Nếu không có lệch đáng kể, đây là kết quả trung tính về công bằng. |
| C4 | Bằng chứng về ràng buộc đơn điệu cho biến thứ bậc (ablation) | T8 | Có. Có thể cho thấy ràng buộc không cần thiết. |

Mỗi contribution có một câu hỏi và một bảng kết quả riêng. Không có contribution nào phụ thuộc vào việc TFM thắng GBDT.

### 5.3 Điều không khẳng định

- Không khẳng định AUROC cao hơn mốc SOTA.
- Không khẳng định TFM tốt hơn GBDT nếu không đạt endpoint.
- Không so số với các bài có giao thức khác (Brier của Nugraha dùng tập 50/50 không so được).

---

## 6. Endpoint và định nghĩa "vượt SOTA" **[chờ chốt]**

Đề xuất: một endpoint chính, hai endpoint phụ, để tránh nhiều so sánh.

| Mã | Vai trò | Định nghĩa | Ngưỡng đạt |
|---|---|---|---|
| E2 (chính) | Contribution C3 | Chênh lệch ECE hoặc calibration slope giữa nhóm thu nhập và học vấn của TFM ensemble | Không lớn hơn LightGBM đã tune |
| E1 (phụ, không kém) | Chặn để C2 không thành báo cáo thất bại | AUROC TFM ensemble trừ AUROC LightGBM đã tune, non-inferiority | Không thấp hơn −0,005 |
| E3 (phụ) | Lợi ích lâm sàng | Net benefit tại ngưỡng 10% đến 20% | Không thấp hơn LightGBM đã tune |

Đề xuất đặt E2 làm chính vì đó là chỗ có khoảng trống rõ nhất. E1 và E3 là phụ.

Giấy phép TabPFN ảnh hưởng đến việc đây có phải mô hình "dùng được" hay không. Cần kiểm tra trước khi chạy (mục 7).

---

## 7. Điều kiện và rủi ro

| Rủi ro | Dấu hiệu | Hành động đã định trước |
|---|---|---|
| Chi phí TFM quá lớn | Thời gian một fold vượt ngân sách đo được ở bước benchmark | Giảm K, giảm kích thước ngữ cảnh, hoặc giảm số seed. Ghi rõ trong paper. |
| TFM không cải thiện AUROC | E1 không đạt | Báo cáo hòa hoặc thua. Vẫn làm C1, C3. |
| Giấy phép không cho dùng | Kiểm tra giấy phép không đạt | Bỏ C2, giữ C1, C3, C4 với GBDT. |
| Lệch nhóm nhỏ | Nhóm có quá ít ca dương | Gộp nhóm, báo cáo kèm cảnh báo. Không kết luận từ nhóm nhỏ. |
| Chọn cấu hình theo test | Có lần thử không ghi trong giao thức | Mọi lựa chọn K, kích thước ngữ cảnh, calibrator đều ghi trong `docs/protocol.md` trước khi chạy. |

Trước khi chạy đầy đủ, cần đo một lần: thời gian và VRAM của một ngữ cảnh 10.000 dòng, và thời gian dự đoán 50.000 dòng test. Kết quả quyết định K và số seed khả thi.

---

## 8. Việc cần làm trước khi viết code

1. Chốt các mục **[chờ chốt]**: nhãn dương, endpoint, dedup, calibration, phiên bản TabPFN.
2. Kiểm tra giấy phép TabPFN bản sẽ dùng và chất lượng cài đặt trên `.venv` mới.
3. Viết `docs/protocol.md` với endpoint, margin 0,005, ngưỡng, seed, phạm vi tuning.
4. Đo chi phí TFM và quyết định K.
5. Sau đó mới viết mã theo cấu trúc trong `docs/kien_truc_repo.md`.

---

## 9. Sơ đồ cần vẽ cho paper

- **F1, quy trình giao thức**: dữ liệu gốc, dedup, group split, tách fit và calibration trong fold, fit, calibrator, ngưỡng, test, nhóm con.
- **F2, kiến trúc TFM ensemble**: sơ đồ trong mục 3.2 được làm gọn cho hình chính.
- Sơ đồ contribution (mục 5.2) làm thành bảng trong phần Giới thiệu, không vẽ hình.

Không vẽ kiến trúc cho Logistic Regression hay LightGBM.
