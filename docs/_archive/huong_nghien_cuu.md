# Domain gap, thiết kế đánh giá và kế hoạch paper: CDC Diabetes Health Indicators (BRFSS 2015)

> **BACKGROUND — không có hiệu lực (2026-12-03).** Đây là tài liệu bối cảnh và khảo sát. Hướng paper hiện hành ở `docs/CHOT_HUONG_A.md`; luật thí nghiệm ở `docs/protocol.md` v1.3.

## 0. Trạng thái và phạm vi

- Đã đọc lại toàn bộ 26 file trong `references/markdown/`. Bản copy `2025-majcherek-...-copy.md` được đọc để đối chiếu, nhưng số liệu lấy từ bản gốc.
- Chưa chọn mô hình cuối cùng. Không có kết luận nào trong tài liệu này là kết quả thực nghiệm.
- Số liệu của bài báo lấy từ file tóm tắt. Chưa đối chiếu với PDF gốc. Trước khi viết paper, cần kiểm tra từng số.
- Các nguồn ở mục 4.2 và 4.3 đã được đọc qua bản HTML arXiv hoặc Europe PMC. Ba nguồn (2505.06753, 1212.2474, 2108.00455) không có bản HTML, nên chỉ đọc được tóm tắt hoặc tiêu đề. Bảng số liệu của nhiều bài không trích được thành văn bản, nên mọi số lấy từ bảng phải đối chiếu PDF trước khi cite.
- Cập nhật 2026-12-03: workspace hiện có đầy đủ `src/`, `scripts/`, `tests/`, `results/`, `.venv/`. Kết quả validation và chẩn đoán nằm trong `results/`. Các số thăm dò cũ chỉ dùng để định hướng; số chính thức phải lấy từ official run.

### Thay đổi so với bản trước

- Mục 4 và 5: thêm các hướng phương pháp mới (calibration có đảm bảo theo nhóm, triage bằng conformal prediction). Bản trước chỉ có TFM ensemble và ràng buộc đơn điệu làm phương pháp.
- Mục 4.3 mới: tổng hợp ý tưởng từ toán, xác suất, thống kê, vật lý, hóa học, kèm đánh giá khả thi. Phần lớn ý tưởng bị loại.
- Mục 5 và 6: endpoint chính chuyển sang calibration theo nhóm (E2), vì đây là hướng có khoảng trống rõ và có thể đo trên OOF.

---

## 1. Kết luận chính

1. Khoảng trống có bằng chứng mạnh nhất là đánh giá sạch và đầy đủ trên chính dataset này: discrimination, calibration, ngưỡng quyết định, decision curve, công bằng theo nhóm, đều có khoảng tin cậy. Trong 26 file, không bài nào làm đủ bộ này trên BRFSS 2015.
2. Một kiến trúc mới không có lý do để kỳ vọng vượt rõ mốc AUROC 0,82 đến 0,83. Các ý tưởng từ vật lý và đại số trong mục 4.3 phần lớn không cải thiện AUROC trên bảng 230.000 dòng. Đóng góp về phương pháp nên nhắm vào calibration có đảm bảo, quyết định (triage) và công bằng theo nhóm, không nhắm vào AUROC.
3. Các con số 0,90 đến 0,99 trong tài liệu có dấu hiệu rò rỉ hoặc khác giao thức. Chênh lệch giữa các mô hình sạch thường nhỏ hơn khoảng tin cậy.
4. Calibration có thể không phải điểm yếu của GBDT trên cỡ mẫu 230.000 dòng. Thăm dò của bản trước cho ECE khoảng 0,004 sau Platt. Muốn đóng góp về calibration, phải chứng minh vấn đề còn tồn tại ở nhóm con hoặc ở ngưỡng quyết định.
5. Chưa có bài nào trong 26 file dùng tabular foundation model (TFM) trên dataset cỡ 250.000 dòng. Đây là khoảng trống thật, nhưng kết quả có thể hòa với GBDT. Thiết kế thí nghiệm phải chấp nhận kết quả hòa và vẫn cho ra paper có giá trị.
6. Giả định ràng buộc đơn điệu trong bản trước có hai biến không có bằng chứng ủng hộ (Income, Education). Mục 9 sửa lại.

---

## 2. Bằng chứng từ 26 file

### 2.1 Số liệu cao thường đến từ quy trình

| Bài | Điểm nghi ngờ | Ghi chú từ bài |
|---|---|---|
| Brown 2024 | SMOTE cho accuracy tăng mạnh. Tác giả cảnh báo dữ liệu tổng hợp làm kết quả lạc quan. | Cùng bài có 89,01% (văn bản) và 89,51% (bảng 9). |
| Rossi 2026 | Tóm tắt ghi SMOTE áp dụng trước bước chia train/test. | Kết quả nội bộ AUC khoảng 0,84. |
| Zafar 2025 | Vị trí ADASYN không rõ. | Bảng 7 recall 0,89; 10-fold CV recall 0,78. |
| Altamimi 2026 | Ghép ba file thành 578.052 dòng, 49.809 dòng trùng. | KNN AUC 0,966. Chính tác giả không dùng để deploy. |
| Islam 2025 | SMOTE và Tomek Links, thứ tự chia không rõ. | Stacking AUC 0,9895. |
| Khokhar 2025 | SMOTE trên tập train. | Test accuracy 92,8% (bảng) và 92,5% (văn bản). Tỷ lệ đái tháo đường ghi 13,07% và 13,93%. |
| Majcherek 2025 | ROS, SMOTE, ADASYN, thứ tự không rõ. | Extra Trees AUC 0,99 (văn bản) và 0,96 (bảng 2). |
| Barzegar 2025 | Pipeline không đủ chi tiết để kiểm tra. | CatBoost AUC 0,967 trên BRFSS. |
| Nguyen 2025 | Dữ liệu cân bằng 70.692 dòng, không báo AUC, không có CI. | Accuracy 75%. |

### 2.2 Calibration và resampling

- Andersen 2026 trên 10 bộ dữ liệu lâm sàng: ROS, RUS, SMOTE làm Brier tăng 0,029 đến 0,080. Median thay đổi ROC-AUC là ROS −0,002, RUS −0,004, SMOTE −0,01. Tác giả khuyến nghị huấn luyện trên dữ liệu gốc và điều chỉnh ngưỡng.
- Zia 2026: TabPFN có adaptive ECE thấp hơn GBDT trên 4/5 bộ dữ liệu nhỏ, chênh 0,004 đến 0,020. Trung bình chênh 0,011. Bảng 4: slope của Cleveland là 0,54 (GBDT) và 0,84 (TabPFN). Điểm hòa vốn năng lượng N* khoảng 6 dự đoán.
- Tanna 2026: SFT làm ECE của TabICL tăng từ 0,0219 lên 0,0768. TabPFN ổn định hơn (zero-shot 0,0276, SFT 0,0287 trên TALENT). Hệ quả cho thiết kế: không fine-tune TabPFN nếu mục tiêu là xác suất đã hiệu chỉnh.
- Kung 2026: đo đủ Brier, slope, ICI, O/E, DCA. Mô hình gradient boosting nội bộ có slope 1,06 và ICI 0,013.

### 2.3 Ngưỡng và lợi ích quyết định

- Nugraha 2026: ngưỡng 0,5 có 1.405 FN và 2.069 FP. Ngưỡng 0,40 giảm FN còn 848 nhưng tăng FP lên 2.688.
- Altamimi 2026: XGBoost ở ngưỡng 0,5 có recall 0,288, specificity 0,951. Bảng 9 có thêm các ngưỡng 0,30, 0,40, 0,333.
- Pall 2026: DCA cho net benefit dương trong khoảng ngưỡng 10% đến 18%.
- Kung 2026: net benefit tối đa của mô hình đầy đủ là 0,105 tại ngưỡng 0,131.

### 2.4 Công bằng và nhóm con

- Kung 2026: sensitivity theo nhóm tuổi của mô hình chính từ 0,38 (40–44) đến 0,94 (75–79).
- Nugraha 2026: FPR theo giới là 0,276 (nữ) và 0,342 (nam). Thu nhập chỉ báo trung bình. Học vấn nhóm 2 và 3 có recall khoảng 0,91 nhưng FPR cao (0,52 đến 0,69), có thể do cỡ mẫu nhỏ.
- Pall 2026: AUC nhóm từ 60 tuổi là 0,607, nhóm 18–39 là 0,742. Tỷ lệ thiếu chủng tộc trên BRFSS là 44,2%.
- Altamimi 2026: bảng 11 chỉ có Sex và Age. Hai dòng Income và Education để trống.
- Majcherek 2025: thu nhập có dạng chữ U ngược, nguy cơ cao nhất ở 20.000–25.000 USD.

Trong 26 file, không bài nào báo cáo calibration theo thu nhập và học vấn kèm khoảng tin cậy trên BRFSS 2015.

### 2.5 Tabular foundation model và chi phí

- Hollmann 2025 (bản Nature, mô tả TabPFN v2): giới hạn 10.000 dòng và 500 đặc trưng. Trên benchmark nhỏ, normalized ROC-AUC của TabPFN default là 0,939, CatBoost default là 0,752.
- Grinsztajn 2025: TabPFN-2.5 khuyến nghị đến 50.000 dòng và 2.000 đặc trưng. Bản v1.0 không cho dùng thương mại. Benchmark dùng 60 cấu hình tuning cho TabPFN và 200 cấu hình cho baseline, không cùng ngân sách.
- Nugrahaningsih 2026: FM thắng 7/8 bộ dữ liệu với cấu hình mặc định. CatBoost không khác biệt có ý nghĩa với FM (Nemenyi p 0,51 đến 0,77). Dữ liệu được lấy mẫu còn 5.000 dòng.
- Gangwani 2025: TabPFN chậm hơn XGBoost khoảng 2.400 lần trên Adult (24,3 giây so với 0,010 giây). Friedman p = 0,74, tức không có khác biệt accuracy có ý nghĩa.

Kết luận: chưa có bằng chứng TabPFN thắng GBDT đã tune trên dữ liệu cỡ 250.000 dòng. Đây là câu hỏi mở.

### 2.6 Đặc trưng, đơn điệu, giải thích

- Aich 2025: 5 đặc trưng (GenHlth, HighBP, BMI, DiffWalk, HighChol) đạt AUC 0,8057. Đủ 21 đặc trưng đạt 0,8270. Khoảng cách khoảng 0,02. Chia train/test một lần, không có CI.
- SHAP nhất quán ở GenHlth, BMI, Age, HighBP, HighChol (Kung, Nugraha, Majcherek, Altamimi, Ali, Khokhar, Barzegar).
- Majcherek 2025: PhysHlth có quan hệ ngược với nguy cơ. Tác giả cho là nghịch lý, có thể do reverse causality.
- Không bài nào trong 26 file dùng ràng buộc đơn điệu.
- Khokhar 2025 báo các chỉ số giải thích (fidelity, faithfulness, stability) nhưng không nêu công thức.

### 2.7 Mốc số liệu trên BRFSS 2015 và các dữ liệu liên quan

| Nguồn | Dữ liệu và giao thức | Kết quả | Dùng làm mốc? |
|---|---|---|---|
| Nugraha 2026 | 69.057 dòng sau dedup, cân bằng 50/50, nested CV, không resampling | CatBoost AUROC 0,827 (±0,004), Brier 0,168 | Có, mốc sạch gần nhất. Brier không so được với dữ liệu gốc vì prevalence khác. |
| Ali 2026 | 253.680 dòng, chia 80/20, có SMOTE và undersampling, thứ tự không rõ | XGBoost AUC 0,8234 | Chỉ tham chiếu. |
| Kung 2026 | BRFSS 2023 (phát triển), BRFSS 2024 (temporal) | GB AUROC 0,81; temporal 0,804 | Tham chiếu phương pháp, không phải dataset 2015. |
| Pall 2026 | NHANES 2015–2020 train, BRFSS 2020–2022 test | XGBoost 0,794 nội bộ, 0,717 ngoại lai | Tham chiếu external validation. |
| Thăm dò bản trước | 229.474 dòng (dedup exact), 5 fold × 3 seed | LightGBM AUROC 0,817; ECE 0,004 sau Platt | Định hướng. Chưa là mốc chính thức. |
| Khokhar, Islam, Altamimi, Zafar, Barzegar, Majcherek, Rossi | Pipeline có rủi ro rò rỉ hoặc không kiểm được | AUC 0,90 đến 0,99 | Không dùng làm mốc. |

Mốc sạch trên BRFSS 2015 hiện là khoảng 0,82 đến 0,83. Mốc này dựa trên một bài và một lần thăm dò, nên cần tái tạo trên cùng giao thức.

---

## 3. Dữ liệu đã kiểm tra

- 253.680 dòng, 21 đặc trưng, nhãn `Diabetes_binary`, cột `ID` là số thứ tự, phải bỏ.
- Không thiếu giá trị. Nhãn 1: 35.346 (13,93%). Nhãn 0: 218.334.
- Dedup exact (đặc trưng và nhãn): loại 24.206 dòng, còn 229.474 dòng, 35.097 dương (15,29%).
- 1.566 nhóm có cùng đặc trưng nhưng khác nhãn (5.218 dòng). Các nhóm này phải nằm cùng fold khi chia dữ liệu (mục 6, bước 2).
- Không có chủng tộc, không có mô-đun SDOH đầy đủ, không có xét nghiệm, không có mốc thời gian.
- Nhóm nhỏ: tuổi 18–24 chỉ khoảng 1,4% dương và có rất ít người (bảng 11 của Altamimi ghi 1.741 người trong tập test). Cần gộp nhóm trước khi tính calibration theo nhóm.
- Nhãn: bài Ali 2026 và mô tả trong `variables.csv` không khớp với file binary. Số 213.703 + 4.631 = 218.334 gợi ý tiền đái tháo đường nằm ở nhãn 0. Cần tải bản 3 lớp để kiểm chứng.

---

## 4. Hướng đóng góp

### 4.1 Các hướng đã có từ bản trước

| Hướng | Điều phải chứng minh | Ai đã làm gần nhất | Rủi ro | Kiểm chứng sớm được không |
|---|---|---|---|---|
| A. Giao thức sạch và đo mức thổi phồng do rò rỉ | Trên cùng dữ liệu, dedup, SMOTE trước chia và chia không theo nhóm làm AUROC tăng bao nhiêu, vượt độ dao động giữa seed hay không. | Nhiều bài cảnh báo (Brown, Altamimi, Islam, Rossi), không bài nào đo trên cùng dữ liệu. | Chỉ là phần audit, ít tính mới về mô hình. | Có. Thăm dò cho +0,014 AUROC khi không dedup. |
| B. Calibration, DCA và công bằng theo thu nhập, học vấn trên BRFSS 2015 | Có sự lệch calibration ở nhóm thu nhập hoặc học vấn đủ lớn để đáng báo cáo, và có ảnh hưởng đến net benefit. | Kung 2026 (dữ liệu 2023, có SDOH). Nugraha 2026 (thu nhập chỉ trung bình). | ECE tổng thể đã nhỏ. Lệch nhóm có thể không đáng kể. | Có, dùng dự đoán OOF đã có. |
| C. TFM ensemble trên 230.000 dòng | TFM ensemble không kém GBDT đã tune quá 0,005 AUROC, và calibration hoặc net benefit tốt hơn. | Zia 2026, Nugrahaningsih 2026 (quy mô nhỏ). | Có thể hòa. Chi phí tính toán cao. Giấy phép v1.0 không thương mại. | Cần đo: learning curve theo số ngữ cảnh, thời gian và VRAM. |
| D. Ràng buộc đơn điệu cho biến thứ bậc | Ràng buộc cải thiện calibration ở nhóm ít mẫu mà không làm AUROC giảm đáng kể. | Không bài nào trong 26 file. | Bằng chứng về chiều đơn điệu chưa đủ (mục 9). Lợi ích nhỏ. | Có. Thăm dò cho AUROC giảm 0,0015. |
| E (tùy chọn). Kiểm định thời gian | Mô hình giữ hiệu năng trên BRFSS 2019, 2021 hoặc 2023. | Kung 2026, Maradesa 2026, Pall 2026. | Phải tải thêm dữ liệu. Không nằm trong dataset hiện có. | Không, cần tải dữ liệu. |

### 4.2 Hướng phương pháp mới (đề xuất)

Mục tiêu là một đóng góp về phương pháp có thể kiểm chứng, không phải kiến trúc có AUROC cao hơn. Các hướng dưới đây đều đo được trên OOF hoặc tập test, và đều có kết quả âm vẫn đọc được.

| Mã | Phương pháp | Điều phải chứng minh | Nguồn ý tưởng (chưa đọc toàn văn) | Đánh giá |
|---|---|---|---|---|
| M1 (đóng góp chính) | Calibration theo nhóm thu nhập × học vấn × tuổi, so với Platt và isotonic theo nhóm. Chọn giữa Venn-Abers (nhị phân) và isotonic theo nhóm sau khi đối chiếu trên OOF. | Lệch calibration theo nhóm giảm đáng kể (ECE, slope, O/E) so với isotonic theo nhóm, với CI không chồng lấn. | Venn-Abers (arXiv 1211.0025, đã đọc: cần fit lại cho mỗi điểm test, chi phí khoảng 2n lần, cần tập calibration tách biệt). Venn multicalibration (arXiv 2502.05676, đã đọc: thực nghiệm chỉ hồi quy, chi phí lớn, cần rời rạc hóa 200 bin). Bài so sánh calibrator 2601.19944: Venn-Abers giảm log-loss trung bình 14,17% trên 30 bài toán, nhưng không đo theo nhóm. | Nền tảng tốt, nhưng chưa bài nào đo calibration theo nhóm. Isotonic theo nhóm có thể gần bằng multicalibration (arXiv 2406.06487). Nếu không thắng isotonic theo nhóm, kết quả M1 là âm và phải báo cáo như vậy. |
| M2 (đề xuất phụ) | Triage bằng split conformal prediction: với ngưỡng cố định, mô hình trả về {0}, {1} hoặc {0,1}. Báo cáo độ phủ, tỷ lệ "không chắc", và sensitivity trên phần có kết luận | Độ phủ đạt mức danh định trên test. Phần "không chắc" tập trung ở vùng xác suất trung gian, và sensitivity trên phần có kết luận cao hơn mức cơ sở | arXiv 2512.14727 (phê phán về giới hạn hữu hạn mẫu), arXiv 2601.01223 | Độ phủ có đảm bảo biên, nhưng chỉ trung bình qua các tập calibration. Khi chỉ calibrate một lần, coverage trên tập đó có thể thấp hơn danh định (arXiv 2512.14727). Coverage theo lớp dương và theo nhóm có thể lệch, nên phải báo cáo riêng. arXiv 2601.01223 là bài hồi quy, không dùng làm bằng chứng cho M2. Đóng góp nằm ở cách báo cáo cho quy trình sàng lọc. Chưa tìm được bài nào làm điều này trên BRFSS 2015, nhưng chưa kiểm tra đầy đủ. |
| M3 (ablation) | Ràng buộc đơn điệu mềm (hạng phạt trong hàm mất mát) thay cho ràng buộc cứng | Vi phạm đơn điệu giảm, AUROC không giảm đáng kể | arXiv 1505.06378 (đã đọc: chỉ có ràng buộc cứng, không có hạng phạt mềm) | Không có nguồn nào đo hạng phạt mềm, nên M3 là ablation thuần thực nghiệm, không có kỳ vọng từ tài liệu. Lợi ích chủ yếu là diễn giải. |
| M4 (đóng góp phụ, thành phần so sánh; không tự nhận là mới) | Ensemble TFM và GBDT với trọng số học trên calibration (lồi, không âm) | Gain so với thành phần tốt nhất vượt độ dao động seed | Stacking thông thường | Không mới. Phải so với trung bình đều và stacking, không được tự nhận là đóng góp. |

Ghi chú về M1: calibrator theo nhóm có thể đổi thứ tự xếp hạng giữa các nhóm, nên AUROC toàn cục có thể đổi. Phải báo cáo cả hai. Van Calster và cộng sự (BMC Medicine 2019) gợi ý khoảng 200 ca có biến cố và 200 ca không biến cố để đánh giá moderate calibration. Nhiều nhóm con của BRFSS không đạt ngưỡng này, nên với nhóm nhỏ chỉ đánh giá weak calibration (intercept và slope) và báo cáo kèm cảnh báo. Nhóm con phải định nghĩa trước, và mỗi nhóm đủ ít nhất 0,5% dữ liệu theo khuyến nghị của arXiv 2406.06487.

### 4.3 Ý tưởng từ toán, lý, hóa: kết quả tìm kiếm và đánh giá

Đã tìm kiếm trên web. Phần lớn nguồn chỉ có tiêu đề và đoạn tóm tắt. Mục này ghi lại những ý tưởng đáng cân nhắc và lý do loại các ý tưởng khác.

**Giữ lại để cân nhắc:**

- Conformal prediction (mục 4.2, M2).
- Venn-Abers và multicalibration (mục 4.2, M1).
- Proper scoring rules và decision curve làm khung báo cáo. Van Calster và cộng sự (BMC Medicine 2019, doi:10.1186/s12916-019-1466-7) nêu Brier phụ thuộc prevalence, nên cần kèm net benefit. Đây là lý do mục 6, bước 8 dùng DCA.
- Hạng phạt đơn điệu mềm (M3).

**Không đề xuất, và lý do:**

| Ý tưởng | Nguồn tìm được | Lý do loại |
|---|---|---|
| Boltzmann classifier | arXiv 2505.06753 | Chỉ đọc được tóm tắt. Tóm tắt cho thấy đây là biến thể kNN theo khoảng cách trong từng lớp, không phải mô hình năng lượng như mô tả trước đó. Mô tả trước là sai. Bỏ. |
| Mạng Hopfield hiện đại cho bảng (Hopular) | arXiv 2206.00664 | Truy hồi trên toàn bộ tập huấn luyện 230.000 dòng rất tốn kém. GBDT thường mạnh hơn trên bảng lớn. |
| Tensor-train cho phân loại bảng | arXiv 1605.05775 | Khó vượt boosting trên dữ liệu này, huấn luyện phức tạp. |
| Dirichlet process cho hồi quy nhị phân | arXiv 1404.5097 | Tốn tính toán. Boosting đã bắt được tương tác phi tuyến. |
| Mô hình ordinal (continuation-ratio) | arXiv 2211.04034 | Dành cho biến phản hồi nhiều mức. Nhãn 0/1 không có lợi ích thêm. Chỉ đáng xét nếu nhãn được mở rộng thành nhiều mức. |
| Metric Riemannian trên đơn hình | arXiv 1212.2474 | Không đọc được nội dung, chỉ có tiêu đề. Bỏ. |
| Luyện mô phỏng (simulated annealing) chọn siêu tham số | arXiv 2511.00133 | Không có lý do để kỳ vọng tốt hơn TPE hay random search với cùng ngân sách. Lợi ích thường nhỏ hơn độ dao động giữa fold. |
| Trọng số ensemble theo Boltzmann | arXiv 2601.17607 | Đã đọc phần lý thuyết. Không có thí nghiệm hay thuật toán áp dụng. Phiên bản rút gọn thường không hơn trung bình đều hoặc stacking. Bỏ. |
| Động học phản ứng hóa học (KiNet) | arXiv 2108.00455 | BRFSS là khảo sát cắt ngang, không có quỹ đạo thời gian. Áp dụng chỉ là ẩn dụ. |
| Lý thuyết trường | Không tìm được nguồn đáng tin cho bảng dữ liệu | Không cân nhắc. |

**Ý tưởng về kiến trúc lai (cần thử nghiệm, độ mới thấp):**

- LLM-Boost (arXiv 2502.02672): dùng dự đoán TabPFN làm nền, GBDT học phần dư. Rủi ro rò rỉ nếu dự đoán TabPFN trên dòng huấn luyện không phải out-of-fold.
- MixturePFN (arXiv 2405.16156): chia ngữ cảnh thành nhiều nhóm, mỗi nhóm một chuyên gia. Báo cáo trên 36 bộ nhỏ. Chưa rõ ở quy mô 230.000 dòng.
- Tree-hybrid MLP (arXiv 2407.09790): ý tưởng lai đã có, cần chứng minh hơn GBDT đã tune.

Các hướng này chỉ đáng thử sau khi có kết quả TFM ensemble và GBDT đã tune. Nếu chúng không vượt ensemble đơn giản, không đưa vào paper như đóng góp.

**Kết luận của mục này:** Với AUROC 0,82 đến 0,83 và 21 đặc trưng rời rạc, các ý tưởng trên cải thiện calibration, tính giải thích hoặc đo độ bất định hơn là AUROC. Đóng góp phương pháp nên là M1 và M2, có thể kèm M3 như ablation.

---

## 5. Định nghĩa SOTA và endpoint cho paper này

Với dữ liệu này, khó chứng minh AUROC vượt rõ mốc 0,82 đến 0,83. Vì vậy không dùng từ "SOTA" cho AUROC. Định nghĩa đề xuất:

- Mọi baseline được tái tạo trên cùng giao thức: Logistic Regression, LightGBM đã tune, CatBoost đã tune, XGBoost đã tune, và cùng một bước calibration. Không so với số của bài khác khi giao thức khác.
- Endpoint chính: **E2** (calibration có đảm bảo theo nhóm, M1). Chênh lệch calibration giữa các nhóm thu nhập và học vấn (ECE, slope, O/E) của phương pháp đề xuất không lớn hơn baseline tốt nhất, và khoảng tin cậy phải rõ.
- Endpoint phụ:
  - E1 (non-inferiority): AUROC của TFM ensemble không kém LightGBM đã tune quá 0,005.
  - E3: Net benefit tại ngưỡng 10% đến 20% không thấp hơn LightGBM đã tune.
  - E4 (kiểm tra tính đúng, không phải thi đua): độ phủ conformal đạt 90% (α = 0,10) trên test, báo cáo theo lớp và theo nhóm (M2).
- Nếu không đạt E2 hoặc E1, paper vẫn có giá trị theo hướng A, B và M2. Paper phải được viết để kết quả âm vẫn đọc được, không chỉ là một bảng AUROC.

---

## 6. Giao thức thí nghiệm: từ chuẩn bị dữ liệu đến đánh giá

Trước khi chạy: viết giao thức thành file riêng (`docs/protocol.md`) gồm endpoint, margin, ngưỡng, số seed, danh sách mô hình, phương pháp calibration và α của conformal. Không sửa giao thức sau khi đã thấy kết quả test.

**Bước 1. Làm sạch.** Bỏ `ID`. Kiểm tra thiếu (không có). Dedup exact theo đặc trưng và nhãn trước khi chia. Lý do: dòng trùng nằm cả ở train và test làm mô hình nhớ mẫu. Đây là cơ chế đã đo được ở bản thăm dò. Giữ thêm bản không dedup để làm kiểm toán.

**Bước 2. Chia ngoài.** StratifiedGroupKFold, nhóm là chữ ký đặc trưng (features). 5 fold, lặp 3 đến 5 seed. Lý do: 1.566 nhóm đặc trưng trùng nhưng khác nhãn phải nằm cùng fold. Nếu không, mô hình học được mẫu từ train rồi gặp lại ở test.

**Bước 3. Tách calibration trong fold train.** Hai lựa chọn: (a) holdout 20% stratified, (b) cross-fitting 5 fold trên train để tạo dự đoán out-of-fold cho calibrator. Đề xuất (b) để không bỏ 20% dữ liệu huấn luyện. Tập calibration này cũng dùng cho M1 và M2. Chọn một, và báo cáo rõ.

**Bước 4. Fit trong fold.** Scaler, encoder, chọn đặc trưng, tuning, calibrator, ngưỡng và tham số conformal chỉ fit trên phần train và calibration của fold. Không fit gì trên test.

**Bước 5. Tuning baseline.** Random search hoặc Optuna, cùng ngân sách (ví dụ 50 cấu hình), trong inner CV. LightGBM mặc định không đủ làm baseline. Nugraha 2026 và Nugrahaningsih 2026 đều tune, và Nugrahaningsih nêu rõ điều này là hạn chế.

**Bước 6. TFM ensemble.** Lấy K ngữ cảnh phân tầng, mỗi ngữ cảnh tối đa 10.000 dòng (TabPFN v2) từ phần fit. Dự đoán trên calibration và test. Lấy trung bình logit. Không fine-tune (Tanna 2026). Thử K và kích thước ngữ cảnh để vẽ learning curve.

**Bước 7. Calibration theo ba cấp.** Áp dụng cho mọi mô hình:
- Cấp toàn cục: Platt, isotonic. Báo cáo raw và calibrated (Andersen 2026).
- Cấp nhóm: isotonic hoặc Platt theo từng nhóm, và Venn-Abers theo nhóm (M1). Nhóm con phải đủ số ca dương tối thiểu, định nghĩa trước trong `groups.yaml`. Nhóm dưới ngưỡng gộp vào nhóm gần nhất.
- Mỗi cấp phải báo cáo cả AUROC toàn cục và AUROC theo nhóm, vì calibration theo nhóm có thể đổi thứ tự xếp hạng.

**Bước 8. Ngưỡng và triage.** Chọn ngưỡng trên calibration, không chọn trên test. Dùng ngưỡng cố định định sẵn: sensitivity 0,80 và 0,90. DCA ở ngưỡng 5% đến 30%. Với M2, tính tập conformal ở α định sẵn trên calibration, rồi áp dụng lên test.

**Bước 9. Đánh giá trên test ngoài.** Bootstrap theo người, 2.000 lần, cho CI. So sánh cặp theo fold và seed: Wilcoxon signed-rank trên 15 cặp, hiệu chỉnh Holm. Nếu so nhiều mô hình: Friedman và Nemenyi (Nugrahaningsih 2026). Với M2: báo cáo độ phủ thực nghiệm và tỷ lệ "không chắc" kèm CI.

**Bước 10. Nhóm con.** Sex; Age gộp còn khoảng 5 nhóm; Income; Education gộp; tương tác Age × Income. Mỗi nhóm báo cáo: N, số ca dương, AUROC, sensitivity tại ngưỡng cố định, FPR, calibration slope, O/E, ECE, CI. Nhóm có quá ít ca dương chỉ báo cáo kèm cảnh báo.

**Bước 11. Ablation.** Có/không ràng buộc đơn điệu cứng (D) và mềm (M3). Có/không calibration theo nhóm (M1). K và kích thước ngữ cảnh. Dedup none/exact. Bỏ nhóm SDOH nhẹ (Income, Education, AnyHealthcare, NoDocbcCost). Bỏ tương tác.

**Bước 12. Chi phí.** Thời gian fit, latency cho mỗi 1.000 dòng, VRAM và RAM, ghi rõ phần cứng (Gangwani 2025). Không báo cáo năng lượng nếu không đo được.

**Bước 13 (tùy chọn). Kiểm định thời gian.** Cần BRFSS 2019, 2021 hoặc 2023. Cần người dùng đồng ý tải dữ liệu.

**Không làm:**
- SMOTE, ROS, RUS trước khi chia.
- Fit calibrator, conformal hoặc chọn ngưỡng trên test.
- Gộp nhiều file BRFSS.
- Dedup sau khi chia.
- Báo cáo chỉ accuracy.
- Tune mô hình trên test.
- Chọn seed, nhóm, hoặc α dựa trên kết quả test.
- Chọn nhóm công bằng sau khi xem kết quả. Nhóm phải định nghĩa từ đặc trưng đầu vào trước khi chạy.

---

## 7. Bảng và đồ thị cần có trong paper

### 7.1 Bảng

| Mã | Nội dung | Học theo bài nào |
|---|---|---|
| T1 | Luồng dữ liệu: 253.680 → 229.474, số fold, phân bố nhãn và nhóm con mỗi fold | Kung 2026 (flow), Pall 2026 (bảng I) |
| T2 | Cấu hình đầy đủ: siêu tham số, không gian tìm kiếm, ngân sách tuning, phiên bản thư viện | Nugraha 2026 (bảng II), Nugrahaningsih 2026 (bảng 3) |
| T3 | Discrimination và calibration: AUROC, AUPRC, Brier, ECE, slope, intercept, ICI, mỗi số có 95% CI. Raw và calibrated (toàn cục và theo nhóm). Tất cả mô hình. | Nugraha 2026 (bảng III), Zia 2026 (bảng 2, 4, 5), Andersen 2026 (bảng 1) |
| T4 | Điểm vận hành tại ngưỡng định sẵn: sensitivity, specificity, PPV, NPV, F1, và TP/FP/FN/TN trên 1.000 người được sàng lọc | Altamimi 2026 (bảng 9), Nugraha 2026 (bảng VII) |
| T5 | Net benefit tại 5 đến 6 ngưỡng | Zia 2026 (bảng 7), Kung 2026 |
| T6 | Công bằng theo nhóm: N, số ca dương, AUROC, sensitivity, FPR, slope, O/E, CI, cho từng cấp calibration | Pall 2026 (bảng III), Nugraha 2026 (bảng IV) |
| T7 | So sánh cặp: hiệu, CI, p (Wilcoxon), p đã hiệu chỉnh Holm | Nugraha 2026 (bảng VIII) |
| T8 | Ablation (D, M3, M1, K, dedup, SDOH) | Nugraha 2026 (bảng V), Rossi 2026 (bảng 2) |
| T9 | Chi phí và phần cứng | Gangwani 2025 (bảng 4 đến 6), Zia 2026 (bảng 6) |
| T10 | Kiểm toán rò rỉ: cùng mô hình với dedup none, dedup exact, SMOTE trước chia, SMOTE sau chia | Mới. Minh họa cho hướng A. |
| T11 | So sánh với công trình liên quan, nêu rõ giao thức của từng bài | Islam 2025 (bảng 3), Altamimi 2026 (bảng 1) |
| T12 | Triage conformal: α, độ phủ thực nghiệm, tỷ lệ "không chắc", sensitivity trên phần có kết luận, theo nhóm | Mới. Minh họa cho M2. |

Bảng chính trong thân bài khoảng 5 đến 6. Phần còn lại đưa vào phụ lục.

### 7.2 Hình

| Mã | Nội dung | Học theo bài nào |
|---|---|---|
| F1 | Sơ đồ quy trình và giao thức (mục 8a) | Kung 2026 (hình 1), Zia 2026 (hình 1), Barzegar 2025 (hình 1) |
| F2 | Sơ đồ kiến trúc TFM ensemble (mục 8b) | Hollmann 2025 (hình 1), Rossi 2026 (hình 1) |
| F3 | ROC và PR, trung bình theo fold, có dải CI | Nugraha 2026 (hình 2, 3), Ali 2026 (hình 4) |
| F4 | Reliability diagram (OOF gộp), raw và calibrated | Zia 2026 (hình 4), Andersen 2026 (hình 3) |
| F5 | Decision curve analysis | Zia 2026 (hình 8), Kung 2026 |
| F6 | Forest plot AUROC và calibration slope theo nhóm | Pall 2026 (hình 4), Andersen 2026 (hình 4) |
| F7 | Reliability theo nhóm thu nhập và học vấn, trước và sau M1 | Mới. Không bài nào có đầy đủ. |
| F8 | Trade-off theo ngưỡng: sensitivity, PPV, FN, FP | Nugraha 2026 (hình 12), Altamimi 2026 |
| F9 | Learning curve: AUROC và ECE theo K và kích thước ngữ cảnh | Mới. Cần để biện minh ensemble. |
| F10 | Pareto chất lượng và chi phí (AUROC hoặc ECE so với latency) | Gangwani 2025 (hình 1), Zia 2026 (hình 9) |
| F11 | SHAP summary và partial dependence cho GenHlth, Age, BMI, Income, Education | Kung 2026 (hình 7), Majcherek 2025 (hình 7) |
| F12 | Kiểm toán rò rỉ: AUROC theo chính sách dữ liệu | Mới. Minh họa cho T10. |
| F13 | Độ phủ và tỷ lệ "không chắc" theo α, kèm sensitivity trên phần có kết luận | Mới. Minh họa cho M2. |

Hình chính khoảng 6 đến 8. F7, F9 và F13 nên đưa vào thân bài vì đây là phần đóng góp mới.

---

## 8. Sơ đồ cần vẽ

**8a. Sơ đồ quy trình (F1). Cần vẽ.** Luồng: dữ liệu gốc, dedup, group split theo fold, trong fold tách fit và calibration, fit mô hình, calibrator (toàn cục và theo nhóm), ngưỡng, conformal, đánh giá trên test, nhóm con. Đây là phần reviewer sẽ hỏi nhiều nhất, và cũng là nơi thể hiện hướng A.

**8b. Sơ đồ kiến trúc (F2). Cần vẽ nếu chọn TFM ensemble.** Luồng: K ngữ cảnh phân tầng từ tập fit, TabPFN (đóng băng), K dự đoán, trung bình logit, calibrator trên tập calibration, ngưỡng định sẵn. Không cần sơ đồ kiến trúc cho LightGBM hay Logistic Regression.

**8c. Sơ đồ đóng góp.** Không cần thành hình chính. Nên làm thành một bảng ngắn trong phần Giới thiệu: mỗi đóng góp (A, B, C, D, M1, M2) ánh xạ tới bảng và hình tương ứng.

Vẽ sau khi chốt hướng, bằng Mermaid, draw.io hoặc TikZ.

---

## 9. Sửa giả định ràng buộc đơn điệu

Mã cũ (theo bản trước) đặt: GenHlth +1, Age +1, BMI +1, Education −1, Income −1.

| Biến | Hướng ghi trong bản trước | Bằng chứng trong 26 file | Đề xuất |
|---|---|---|---|
| GenHlth | +1 | SHAP top ở nhiều bài. Majcherek: tự đánh giá fair hoặc poor có nguy cơ cao nhất. | Giữ +1. Kiểm bằng partial dependence. |
| Age | +1 | Xie 2019: OR tăng theo tuổi. Majcherek: đỉnh ở 65–69. | Giữ +1 nhưng kiểm, vì có thể bão hòa hoặc giảm sau 65–69. |
| BMI | +1 | Xie 2019: béo phì OR 4,17. Majcherek: tăng mạnh ở 25–30, không nêu sau đó. | Giữ như giả thuyết. Kiểm bằng partial dependence. |
| Income | −1 | Majcherek: chữ U ngược, đỉnh 20.000–25.000. Horestani: tương quan với GenHlth, không đơn điệu rõ. | Bỏ khỏi ràng buộc cứng. Đưa vào ablation. |
| Education | −1 | Không có bài nào nêu chiều rõ ràng. Nugraha: nhóm nhỏ có recall cao. | Bỏ khỏi ràng buộc cứng. |

Chuyển sang ràng buộc cứng chỉ khi partial dependence xác nhận chiều. Ràng buộc mềm (M3) là ablation. Mã trong workspace hiện không có, nên không sửa được ngay.

---

## 10. Sửa các chỗ sai trong bản trước

- Hollmann 2025 là bản Nature mô tả TabPFN v2. Bản trước ghi là v1. Sai.
- Mục 7 bản trước ghi mã ở `src/diabetes/` và kết quả ở `results/`. Hiện không có trong workspace.
- Câu "AUROC 0,82 đến 0,83 là mức khi không có rò rỉ" là suy luận từ một bài và một lần thăm dò. Sửa thành "mốc quan sát được".
- Không so sánh Brier giữa các nghiên cứu khi prevalence khác nhau. Brier 0,168 của Nugraha 2026 dùng tập 50/50, không so được với Brier trên dữ liệu gốc.
- Bản trước gọi endpoint E2 là chính nhưng vẫn để các định nghĩa SOTA chung chung. Bản này cố định E2 làm endpoint chính và ghi rõ không dùng "SOTA" cho AUROC.

---

## 11. Quyết định đã chốt và việc còn lại

**Đã chốt:**

1. Đóng góp chính: M1 (calibration theo nhóm). Đóng góp phụ: M2 (triage conformal), M3 (ràng buộc đơn điệu mềm, ablation), M4 (ensemble TFM và GBDT, thành phần so sánh, không tự nhận là mới).
2. α của conformal: 0,10.
3. Trước khi viết paper, đọc toàn văn các nguồn ở mục 4.2 và 4.3. Đã đọc xong qua HTML hoặc Europe PMC, trừ ba nguồn không có bản HTML (xem mục 0).

**Hệ quả từ việc đọc toàn văn, cần xử lý trong `protocol.md`:**

- Venn-Abers cần fit lại cho mỗi điểm test. Với 230.000 dòng, phải chọn: Venn-Abers cho nhị phân (chi phí cao, cần kiểm tra thời gian) hoặc isotonic theo nhóm (rẻ, là baseline bắt buộc để M1 có ý nghĩa). Nên benchmark cả hai trên OOF trước khi chốt.
- TabPFN-2.5 khuyến nghị tối đa 50.000 dòng ngữ cảnh. Giấy phép của bản 2.5 chỉ cho nghiên cứu và đánh giá nội bộ. Cần đọc điều khoản trước khi dùng cho paper.
- MixturePFN (arXiv 2405.16156) chia ngữ cảnh bằng K-means và định tuyến từng mẫu test tới một prompt. Đây là lựa chọn thay cho cách chia ngữ cảnh ngẫu nhiên phân tầng trong `thiet_ke_mo_hinh.md` mục 3.2. Cần quyết định cách nào dùng trước khi chạy, và cách đó phải fit trên train fold.
- LLM-Boost (arXiv 2502.02672) dùng logit TabPFN làm đầu vào cố định, GBDT học phần dư. Đây là ứng viên thay thế cho M4, nhưng rủi ro rò rỉ cao nếu logit trên dòng huấn luyện không out-of-fold.
- Các bảng số của Hopular, MixturePFN, T-MLP, TabPFN-2.5 không trích được. Số liệu từ các bài này chỉ dùng trong phần Giới thiệu sau khi đối chiếu PDF.

**Việc còn lại trước khi viết paper:**

- Viết `docs/protocol.md` với các mục trên, α = 0,10, nhóm con định nghĩa trước, và phương pháp calibration theo nhóm.
- Kiểm tra giấy phép TabPFN-2.5 và phiên bản dùng.
- Quyết định nhãn dương (binary hay 3 lớp), dedup, và việc có tải BRFSS 2019, 2021, 2023 cho kiểm định thời gian không.
- Chọn venue. Điều này quyết định số hình và mức chấp nhận kết quả hòa.
- Đối chiếu PDF cho mọi số liệu trong bảng ở mục 2 và mục 4.

