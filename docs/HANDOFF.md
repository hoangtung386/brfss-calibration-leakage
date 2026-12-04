# Bàn giao dự án — 2026-12-04

Tài liệu này để một agent khác tiếp quản mà không cần hỏi lại. Đọc hết một lần
(~10 phút), chạy mục 0.2 để tự kiểm chứng, rồi làm đúng mục 5.

Đường dẫn gốc: `/home/hoangtung386/Research/cdc_diabetes_health_indicators`
Python: `.venv/bin/python`. Máy 8 core, không GPU dùng được cho ORDCAL.

---

## 0. Bắt đầu ở đây

### 0.1 Ba câu tóm tắt

1. Đây là nghiên cứu về **đánh giá công bằng và hiệu chỉnh xác suất** cho mô
   hình dự đoán đái tháo đường trên BRFSS 2015 (229.474 dòng sau dedup).
2. Paper không phải "phương pháp mới thắng baseline". Paper là: **hai lỗi đánh
   giá, mỗi lỗi thổi phồng ~0,014 AUROC — lớn hơn chênh lệch giữa các mô hình —
   và khi sửa cả hai thì thứ hạng đảo ngược**.
3. Toàn bộ số liệu đã xong và tái lập bit-for-bit. **Không train lại.**

### 0.2 Bốn lệnh tự kiểm chứng (chạy trước khi tin bất cứ điều gì)

```bash
cd /home/hoangtung386/Research/cdc_diabetes_health_indicators

git log --oneline | head -3          # phải thấy 360a4aa và 4ffc24e
ls results/selection/*.json | wc -l  # 75
ls results/selection_used/*.json | wc -l  # 75
ls results/predictions/*.parquet | wc -l  # 15
.venv/bin/python -m pytest -q        # 73 passed
```

Nếu một con số lệch, dừng lại và đọc mục 8 trước khi làm gì tiếp.

---

## 1. Dự án là gì

| Thành phần | Nội dung |
|---|---|
| Dữ liệu | BRFSS 2015, `dataset/original.csv`, 253.680 dòng gốc → 229.474 sau dedup exact |
| Nhãn | `Diabetes_binary`, 21 đặc trưng, không có giá trị thiếu |
| Chia | StratifiedGroupKFold 5 fold, nhóm = chữ ký 21 đặc trưng, seed {3,4,5} |
| Hiệu chỉnh | 3 trạng thái: `raw`, `isotonic_global`, `isotonic_cell` (theo ô thu nhập × học vấn × tuổi) |
| Mô hình | logreg, lightgbm, xgboost, catboost, **ordcal** |
| ORDCAL | Mạng cộng tính, mã hoá thermometer cho biến thứ bậc, huấn luyện từ đầu, có hạng phạt smooth-ECE theo ô |
| Đơn vị | 5 model × 3 seed × 5 fold = **75 lần fit** |

### 1.1 ORDCAL, nói đúng

Hạng phạt smooth-ECE trong loss **không có tác dụng đo được**: nó chiếm ~0,02%
BCE, và λ = 0 được chọn ở 6/15 fold. Đừng viết "ORDCAL tối ưu calibration trong
lúc train" — không có bằng chứng. ORDCAL hiện là **mạng cộng tính không có phạt
hoạt động**. Nếu paper nói về ORDCAL, phải nói đúng như vậy.

### 1.2 Câu chuyện paper (ba tầng)

1. **Tầng phương pháp.** Trên benchmark này, hai thao tác đánh giá tưởng như vô
   hại lại thổi phồng kết quả ~0,014 AUROC mỗi cái:
   - không dedup trước khi chia;
   - fit calibrator trên đúng những dòng dùng để chấm điểm nó.
2. **Tầng thực nghiệm.** Trên validation, ORDCAL đứng **cuối** (0,8137 so với
   0,8295–0,8299). Trên test đánh giá sạch, ORDCAL đứng **đầu** cả AUROC, Brier
   và Sens@80.
3. **Tầng endpoint.** E1 và E2 (đăng ký trước) **đạt ở cả 3 seed**. Đây là kết
   quả dương, không phải kết quả âm.

Câu chốt dùng được trong Abstract: *"Hai lỗi đánh giá, mỗi lỗi lớn hơn khoảng
cách giữa các mô hình mà benchmark định so sánh, đã đảo ngược thứ hạng."*

---

## 2. Trạng thái đã xác minh (2026-12-04, 13:35)

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Git | 2 commit, tag `pre-reset` | `360a4aa`, `4ffc24e` |
| Cấu hình đóng băng | 75/75, có `code_sha256`, `protocol_sha256`, `test_rows_read: false` | `results/selection/` |
| Official run | 75/75 frozen refit | `results/selection_used/` |
| Dự đoán test | 15 file, đủ 3 trạng thái hiệu chỉnh | `results/predictions/` |
| Metrics | 15 file | `results/metrics/` |
| Bảng | fold, oof, subgroup, leakage, comparator | `results/tables/` |
| Hình | reliability, decision curve | `results/figures/` |
| Endpoint | E1 ✅, E2 ✅ (3/3 seed), E3 1/3 | `results/endpoints.json` |
| Tái lập | khớp bản chạy cũ **bit-for-bit**, max abs diff `0.00e+00` trên 65 cặp | đã kiểm |
| Test | 73 passed, ruff sạch | đã kiểm |

### 2.1 Kết quả test (trạng thái đã chọn, trung bình 5 fold × 3 seed)

| Model | AUROC | Brier | Sens@80 |
|---|---|---|---|
| **ordcal** | **0,8135** | **0,10607** | **0,7998** |
| catboost | 0,8121 | 0,10661 | 0,7812 |
| xgboost | 0,8119 | 0,10666 | 0,7805 |
| lightgbm | 0,8117 | 0,10666 | 0,7809 |
| logreg | 0,8037 | 0,10853 | 0,7840 |

### 2.2 Endpoint (bootstrap 2000, CI 95%, phải đạt cả 3 seed)

| Endpoint | Kết quả | Diễn giải |
|---|---|---|
| E1 — non-inferior AUROC | **PASS 3/3** | diff +0,00165 … +0,00189, CI không chứa 0 |
| E2 — GECE so baseline | **PASS 3/3** | ORDCAL 0,0057–0,0068 vs comparator 0,0107–0,0131; diff −0,0040 … −0,0074 |
| E3 — net benefit | 1/3 (seed 5) | chỉ báo cáo, không phải endpoint chính |

Lưu ý trung thực: comparator của E2 được chọn theo GECE **validation**, mà GECE
validation của baseline là số in-sample (xem 2.3), nên việc chọn comparator dựa
trên một chỉ số bị thổi phồng. Phải ghi vào Limitations.

### 2.3 Rò rỉ do trùng lặp (B1)

`results/tables/leakage_audit.csv`, một mô hình, một lần chia mỗi ô:

| dedup | split | AUROC |
|---|---|---|
| none | random | 0,8294 |
| none | signature | 0,8286 |
| exact | random | 0,8143 |
| exact | signature | 0,8149 |

**Dedup đáng 0,0137–0,0152. Chia theo nhóm chỉ đáng 0,0008.** Viết đúng như vậy:
người đọc chỉ đổi sang group split sẽ không tái lập được hiệu ứng và sẽ kết luận
paper sai.

### 2.4 Hiệu chỉnh in-sample (phát hiện thứ hai)

Đo trên một fold (logreg, C=10, seed 3, fold 0):

| Đo trên | AUROC |
|---|---|
| validation, điểm thô | 0,8071 |
| test, điểm thô | 0,8079 |
| validation, isotonic toàn cục | 0,8083 |
| test, isotonic toàn cục | 0,8074 |
| **validation, isotonic theo ô** | **0,8211** (+0,0140) |
| **test, isotonic theo ô** | **0,8044** (−0,0035) |

Cơ chế: `isotonic_cell` được fit trên chính các dòng validation rồi chấm trên
các dòng đó. Vì calibrator fit **theo ô**, nó đưa thông tin nhãn của ô vào điểm
số, làm AUROC tăng 0,014 trên giấy và giảm 0,003 trên dữ liệu thật (do tạo
ties). Quy tắc chọn trạng thái theo GECE vì thế chọn `isotonic_cell` ở **60/60
fold** baseline.

**Hệ quả bắt buộc:** trường `auroc`, `gece`, `ece` trong `results/selection/*.json`
của 4 baseline là **in-sample**, không được xuất hiện như "validation
performance" trong paper. Được dùng: test AUROC ở cả 3 trạng thái, và validation
AUROC thô trong `results/validation_only/*_search.csv`.

### 2.5 Nhóm con (B3)

`results/tables/subgroup_calibration.csv`. Tín hiệu chính:

- Calibration slope theo tuổi: 18–34 là **0,295**; 35–44 là 0,79; 70+ là 0,693.
- Thu nhập thấp 0,714 vs cao 0,722 — chênh lệch nhỏ.
- Nhóm 18–34 chỉ báo slope/intercept, không báo AUROC theo nhóm (không đủ 200
  dương/200 âm).

---

## 3. Sáu bất biến. Vi phạm là mất paper.

1. **Không ghi vào `results/selection/`.** Chỉ `scripts/freeze_selection.py` được
   ghi. Mọi thứ khác ghi `results/selection_used/`, `results/tables/`.
2. **`code_hash` phủ `src/diabetes/**/*.py` + `configs/models/*.yaml`.** Sửa một
   file trong đó làm 75 hồ sơ đóng băng hết hiệu lực và `run_grid.py` sẽ **dừng
   trước khi đọc test**. Nếu buộc phải sửa: sửa xong chạy lại
   `scripts/freeze_selection.py` (nó tính lại từ `results/validation_only/`, an
   toàn), nhưng **không được đổi logic chọn**.
3. **Phân tích mới đặt trong `scripts/`**, không trong `src/`. Như vậy không phá
   hash. Đây là lý do `scripts/calibration_inflation.py` nằm ở `scripts/`.
4. **Không train lại.** Kết quả đã tái lập bit-for-bit. Chạy lại chỉ tốn 1,5 giờ
   và không đổi số nào.
5. **Một dataset.** Không thêm Pima, Heart, BRFSS năm khác. Mục tiêu Q3/Q4, thêm
   dataset chỉ có giá trị cho Q2 và tốn một tuần.
6. **Không nộp tạp chí bắt buộc APC.** Không có ngân sách. Chỉ nộp bản
   subscription của tạp chí hybrid.

---

## 4. Điều đã làm trong đợt reset này

- `git init` + commit `4ffc24e` (tag `pre-reset`) + commit `360a4aa`.
- Artifact cũ (181 MB, 9 thư mục chồng nhau) → `results/_archive_v12/`, không xoá.
- Bốn thư mục `selection*` trùng chức năng → còn một `results/selection/` dựng từ
  bản đóng băng 05:01 (đủ 75/75 hash).
- `code_hash` chuyển vào `src/diabetes/io.py` để chỉ có một nguồn.
- `fit_frozen` (`fold.py`), `verify_frozen` + `used_record` (`runner.py`),
  `run_grid.py --mode frozen|tune` (mặc định lấy từ protocol).
- `choose_comparator` không còn ghi vào `selection/`, nay ghi `tables/`.
- Docs còn 3 file; `docs/_archive/` cho phần lịch sử. `scripts/_archive/` cho
  prototype và ablation.
- `dataset/features.csv`, `dataset/targets.csv` → `dataset/_unused/` (không code
  nào đọc).

---

## 5. Việc còn lại. Làm đúng thứ tự này.

### Việc 1 — Bảng cross-fitted calibration (BẮT BUỘC, ~40 phút)

Script **đã viết xong và đã qua ruff**, nhưng **chưa chạy lần nào** (lần smoke bị
huỷ). Đây là việc đầu tiên.

```bash
.venv/bin/python scripts/calibration_inflation.py --models logreg
```

Chạy 15 fold logreg trước để xác nhận script đúng, xem bảng in ra hợp lý. Sau đó
chạy đủ:

```bash
nohup .venv/bin/python -u scripts/calibration_inflation.py \
  > results/calibration_inflation.log 2>&1 &
```

Khoảng 40 phút (4 baseline × 15 fold refit + calibration hai lần mỗi trạng thái).

**Xong khi:** `results/tables/calibration_inflation.csv` tồn tại, có 60 dòng cho
baseline (4 model × 15) + 15 dòng `raw` cho ordcal, và thoả:

- `in_auroc` của `isotonic_cell` cao hơn `in_auroc` của `raw` (cùng model), cỡ 0,013–0,014 (logreg 0,014; catboost, lightgbm, xgboost 0,013). Đó là mức thổi phồng thật. *(Sửa ngày 2026-12-04. Bản 13:35 ghi "`in_auroc − cf_auroc` cỡ 0,010–0,015", là đặt tên nhầm: hiệu `in − cf` ≈ 0,019 gộp cả thổi phồng (`in − raw`) lẫn mất do ties (`cf − raw` ≈ −0,006). Dòng này không phải tiêu chí đăng ký trước; protocol.md không có nó.)*;
- `cf_auroc` của `isotonic_cell` ≈ `test_auroc` của `isotonic_cell`, tức không
  còn khoảng cách validation–test;
- `raw` có `in_auroc ≈ cf_auroc`.

Nếu ba điều đó không đúng, **dừng và báo**, đừng viết paper. Nghĩa là mô hình
hiện tại của hiện tượng sai.

**Vì sao bắt buộc:** hiện chỉ có bằng chứng một fold. Reviewer sẽ nói "n=1".

### Việc 2 — Đọc và diễn giải endpoint (~15 phút)

Đọc `results/endpoints.json`. Viết đúng ba câu: E1 đạt 3/3, E2 đạt 3/3, E3 chỉ
seed 5. Không đổi định nghĩa endpoint. Ghi vào Limitations rằng comparator của
E2 được chọn trên một chỉ số validation in-sample.

### Việc 3 — Hình (~2 giờ)

Đã có `reliability.png`, `decision_curve.png`. Cần thêm:

- biểu đồ cột 4 điều kiện leakage (0,8294 / 0,8286 / 0,8143 / 0,8149), làm rõ
  dedup là nguyên nhân;
- biểu đồ `in` vs `cf` vs `test` AUROC cho 3 trạng thái hiệu chỉnh (từ Việc 1);
- reliability theo nhóm tuổi, nếu `build_report.py` chưa vẽ.

Hình vẽ từ `results/tables/*.csv`, không tự bịa số.

### Việc 4 — Viết paper (~3 ngày)

Mục 6 là dàn bài. Viết bằng tiếng Anh. Mọi con số lấy từ `results/`, không gõ
tay từ trí nhớ.

### Việc 5 — Nộp

Thứ tự: **Journal of Medical Systems** (Q2, Springer hybrid, nộp subscription =
0 đồng) → desk-reject thường dưới 2 tuần → **Journal of Healthcare Informatics
Research** (Q3, Springer hybrid) → **Journal of Applied Statistics** (Q3) →
**Informatics for Health and Social Care** (Q4). Không nộp MDPI, PLOS ONE,
Scientific Reports, BMC: đều bắt trả APC.

### Việc tùy chọn (P2, chỉ làm nếu còn ngày)

`scripts/leakage_calibration.py`: đo ECE/GECE theo 4 điều kiện leakage, để trả
lời "rò rỉ có tạo ra công bằng giả không". Đây là claim mạnh nhất còn thiếu,
nhưng paper vẫn sống nếu không có. Đặt ở `scripts/` để không phá hash.

---

## 6. Dàn bài paper

Tiêu đề gợi ý: *Two evaluation artifacts larger than the model differences they
are meant to measure: a calibration and fairness benchmark on BRFSS 2015.*

| Mục | Nội dung | Số lấy từ |
|---|---|---|
| Abstract | hai mức thổi phồng ~0,014; đảo thứ hạng; E1/E2 đạt 3/3 | 2.1–2.4 |
| 1. Intro | benchmark đái tháo đường; chênh lệch giữa model chỉ 0,001–0,002; hai lỗi đánh giá lớn hơn thế | 2.1, 2.3 |
| 2. Related work | leakage do trùng lặp; calibration in-sample; subgroup fairness | tài liệu |
| 3. Data & protocol | dedup, group split, 3 trạng thái, frozen refit, endpoint đăng ký trước | `docs/protocol.md` |
| 4.1 Lỗi 1 — dedup | bảng 4 ô | `leakage_audit.csv` |
| 4.2 Lỗi 2 — calibrator in-sample | bảng in/cf/test, 3 trạng thái | `calibration_inflation.csv` |
| 4.3 Đảo thứ hạng | ORDCAL cuối validation, đầu test; 3 chỉ số | `fold_summary.csv` |
| 4.4 Endpoint | E1/E2 đạt 3/3, E3 1/3 | `endpoints.json` |
| 4.5 Nhóm con | slope 0,295–0,79 theo tuổi; nhóm nào ước lượng được | `subgroup_calibration.csv` |
| 5. Discussion | vì sao hai lỗi này phổ biến; khuyến nghị thực hành | — |
| 6. Limitations | comparator chọn trên chỉ số in-sample; một dataset; ORDCAL không có phạt hoạt động; test đọc một lần | — |
| 7. Conclusion | — | — |

**Không viết** ORDCAL là phương pháp mới thắng baseline. Viết: ORDCAL là mô hình
đơn giản, không có phạt hoạt động, và chính vì thế nó không bị hai lỗi đánh giá
làm nhiễu.

---

## 7. Cấu trúc repo

```
configs/        protocol.yaml, groups.yaml, models/*.yaml
dataset/        original.csv (chỉ đọc); _unused/ chứa 2 file dẫn xuất
docs/           protocol.md, CHOT_HUONG_A.md, kien_truc_repo.md, HANDOFF.md
                _archive/  (3 tài liệu lịch sử)
references/     tài liệu tham khảo, không commit
scripts/        make_splits → run_validation_search → freeze_selection
                → run_grid → run_leakage_audit → build_report
                calibration_inflation.py (mới)
                _archive/ (prototype, ablation)
src/diabetes/   data, models, tuning, calibration, metrics, stats,
                experiments, reporting
tests/          73 test
results/        selection/ (75 hash), selection_used/ (75), validation_only/,
                predictions/, metrics/, tables/, figures/, _archive_v12/
```

Ba tài liệu có hiệu lực, theo thứ tự: `docs/CHOT_HUONG_A.md` (hướng) →
`docs/protocol.md` (luật, v1.3) → `docs/kien_truc_repo.md` (bản đồ).

---

## 8. Bẫy đã gặp. Đừng lặp lại.

| Bẫy | Triệu chứng | Cách tránh |
|---|---|---|
| Grid ghi đè bằng chứng | 66/75 hồ sơ đóng băng bị xoá ngày 04/12 | Không ghi vào `selection/`; guard hash đã có |
| Log rỗng vì buffer | chạy 7 giờ, `run_grid.log` 0 byte | luôn `python -u`, hoặc `PYTHONUNBUFFERED=1` |
| Một fold bệnh lý | `ordcal_s4_f2` chạy 3h51 thay vì 18 phút, CPU 200%, không I/O, không swap | đã bỏ đường tune lại; nếu tái diễn, xem `best_iteration` có chạm `max_epochs` 200 |
| Số giờ trong docs cũ | `ke_hoach_refactor.md` ghi 45–50 giờ | đã archive; thực tế 12–24 phút/fold sweep, ~50 giây/fold refit |
| `pgrep` bắt nhầm shell | tưởng process đã chết | dùng `pgrep -af "scripts/run_grid.py"` |
| `auroc` trong selection record | tưởng là validation performance | đó là in-sample, xem 2.4 |

---

## 9. Những gì tuyệt đối không làm

- Không xoá `results/_archive_v12/` hay `results/selection/`.
- Không đổi `configs/protocol.yaml` (hash `478d7077`) hay `configs/models/*.yaml`.
- Không đổi luật chọn cấu hình. Luật đã đăng ký trước; sự suy biến của nó là một
  phát hiện, không phải lỗi cần sửa.
- Không thêm dataset.
- Không nộp tạp chí APC.
- Không báo cáo validation AUROC/GECE của baseline như thể là hiệu năng ngoài mẫu.
- Không tuyên bố hạng phạt ORDCAL có tác dụng.

---

## 10. Mẫu báo cáo sau mỗi việc

```
Việc: <số và tên>
Đã chạy: <lệnh>
Kết quả: <số cụ thể>
Kiểm chứng: <lệnh kiểm + output>
Sai lệch so với bàn giao: <không có / mô tả>
Việc tiếp theo: <số>
```

Nếu một con số lệch khỏi tài liệu này, báo trước khi sửa bất cứ thứ gì. Bàn giao
này được viết lúc 13:35 ngày 04/12/2026, sau khi đã kiểm bằng lệnh, không phải
từ trí nhớ.
