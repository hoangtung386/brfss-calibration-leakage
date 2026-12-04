# CHỐT HƯỚNG A — Benchmark + kết quả âm

**Ngày chốt:** 2026-12-03, 23:45 (giờ máy).
**Trạng thái:** có hiệu lực. Đây là file chỉ đạo hướng đi cho mọi agent làm việc trong repo này.
**Thứ tự hiệu lực khi mâu thuẫn:**
1. File này — hướng đi, phạm vi, những việc bị cấm.
2. `docs/protocol.md` v1.3 — luật thí nghiệm.
3. `configs/protocol.yaml` — giá trị cụ thể.
4. Các docs còn lại — bối cảnh lịch sử, không có hiệu lực.

---

## 0. Chốt venue và cấu trúc paper (2026-12-03, 23:55)

Người dùng đã chốt: **Q3/Q4 Scopus là đủ, không có ngân sách APC.** Ba hệ quả bắt buộc:

**0.1 — Không mở rộng dataset.** Đây là quyết định phạm vi, không phải gợi ý. Thêm Pima/Heart/BRFSS năm khác chỉ có giá trị cho Q2 và tốn ~1 tuần; với trần Q3/Q4 thì đó là thời gian chết. **Một dataset duy nhất (BRFSS 2015, sau dedup 229.474 dòng).** Không viết loader mới. Không sửa `data/load.py` cho dataset khác.

**0.2 — Headline là B1, không phải B2.** Cấu trúc paper:

| Vị trí | Nội dung |
|---|---|
| Tiêu đề + Abstract | Phân rã leakage: dedup đáng ~0,014 AUROC, group-split đáng ~0,000 |
| Contribution 1 (chính) | B1 + chiều calibration/fairness của leakage (mục 0.3) |
| Contribution 2 (phụ) | B3 — nhóm nào ước lượng được, nhóm nào không |
| Mục Discussion | B2 — hạng phạt trong lúc train không thay thế được hiệu chỉnh hậu kỳ |

**B2 không được xuất hiện trong Abstract hay phần Kết quả chính.** Đó là tự phê bình phương pháp nội bộ; reviewer Q3 sẽ coi là tầm thường nếu đứng ngang hàng B1. Nó chỉ có giá trị như một cảnh báo thực hành ở Discussion.

**0.3 — B1 phải có thêm chiều calibration/fairness.** Nếu B1 chỉ báo AUROC thì đó là kết quả đã biết trong literature và sẽ bị từ chối vì "incremental". Phải trả lời: leakage có làm **ECE, GECE, calibration slope, và khoảng cách giữa nhóm** trông tốt hơn thực tế không? Đây là phần chưa ai trả lời gọn và là thứ duy nhất nâng paper khỏi mức "replication". Việc này dùng lại `reporting/` + `metrics/` sẵn có, ~1 ngày compute.

**0.4 — Venue: chỉ nộp bản subscription, không trả APC.** Cơ chế: chọn tạp chí **hybrid** (Springer/SAGE/Elsevier), khi accepted thì từ chối Open Access và giữ bản subscription — **miễn phí**. Không nộp MDPI, PLOS ONE, Scientific Reports, BMC (đều bắt trả APC; BMC chỉ giảm giá, không miễn cho Việt Nam).

Danh sách đích, theo thứ tự nộp:

| Thứ tự | Tạp chí | Nhà XB | Quartile | Ghi chú |
|---|---|---|---|---|
| 1 | Journal of Medical Systems | Springer (hybrid) | Q2 | Gần scope nhất; nộp subscription = 0 đồng |
| 2 | Health Informatics Journal | SAGE (hybrid) | Q2–Q3 | Nhận paper ứng dụng + phương pháp đánh giá |
| 3 | Journal of Healthcare Informatics Research | Springer (hybrid) | Q3 | Mới hơn, bar thấp hơn |
| 4 | Journal of Applied Statistics | Taylor & Francis (hybrid) | Q3 | Cứu cánh nếu 3 cái trên từ chối |
| 5 | Informatics for Health and Social Care | T&F (hybrid) | Q4 | Chốt hạ, gần như chắc nhận |

Kiểm lại quartile và chính sách hybrid tại thời điểm nộp — hai thứ này đổi theo năm. Nếu một tạp chí chuyển sang full-OA thì bỏ khỏi danh sách, không trả tiền.

## 0.5 Trạng thái sau reset 2026-12-04 và lịch trình

Đội agent cũ đã dừng. Một người điều phối duy nhất. Quyết định: **giữ kết quả đã có, không làm lại từ đầu** — vì chúng tái lập được và đã có hash, còn viết lại chỉ tạo ra đúng những con số đó.

Đã xong:

- Git lần đầu, commit `4ffc24e`, tag `pre-reset`.
- `results/_archive_v12/` giữ toàn bộ artifact cũ (181 MB), không xoá.
- `results/selection/` = 75 hồ sơ đóng băng, đủ hash, protocol hash `478d7077`.
- Frozen refit: `fit_frozen` trong `fold.py`, guard hash trong `runner.py`, `run_grid.py --mode`.
- 73 test xanh, ruff sạch. Docs còn 3 file, `docs/_archive/` cho phần lịch sử.

Lịch trình, mỗi mốc kiểm được bằng một lệnh:

| Mốc | Việc | Xong khi |
|---|---|---|
| D0 chiều 04/12 | Official run xong; verify `selection/` không đổi; sửa `choose_comparator` ghi ra `tables/`; `build_report.py` | 75 hồ sơ `selection_used/`, 15 predictions, `endpoints.json` |
| D0 tối 04/12 | `run_leakage_audit.py` chạy lại bằng code hiện tại | bảng 4 điều kiện, đúng số cũ |
| D1 05/12 | Mở rộng audit sang ECE/GECE/slope theo nhóm (claim mới: "leakage tạo công bằng giả") | bảng B1 đủ 4 chỉ số × 4 điều kiện |
| D1 05/12 | Hình: reliability, decision curve, leakage bar | 3 hình lưu ở `results/figures/` |
| D2–D4 06–08/12 | Viết paper: Abstract → Results → Discussion | bản nháp đủ mục, mọi số lấy từ `results/tables/` |
| D5 09/12 | Rà soát, format, nộp | submission ID |

Nếu D1 cho kết quả "leakage không ảnh hưởng calibration/fairness", paper vẫn sống nhưng hạ xuống Q4: nộp thẳng `Informatics for Health and Social Care`, không thử từ trên.

---

## TL;DR cho agent (đọc 7 dòng này trước)

1. Paper là **benchmark + kết quả âm**, không phải paper "phương pháp mới thắng baseline".
2. **Không đọc test** cho đến khi cấu hình đóng băng và guard hash được bật.
3. **Không sửa `src/`, `scripts/`, `configs/` khi sweep ORDCAL đang chạy.** Mỗi fold là một process Python mới, nên sửa giữa chừng làm các fold chạy bằng các phiên bản code khác nhau.
4. **Không tune lại** khi chạy official: refit đúng cấu hình đã freeze, không chạy lại 30 ứng viên.
5. **Không đổi selection rule** cho phân tích chính. Chỉ báo cáo sensitivity analysis.
6. **Không xóa** `results/_archive_v12/` (chứa `diagnosis/`, `prototype/`, `validation_only_v11_backup/`) — đó là bằng chứng cho phần "đã thử và sửa".
7. **Không mở rộng dataset, không đụng APC.** Một dataset, nộp bản subscription của tạp chí hybrid. Chi tiết mục 0.

---

## 1. Vì sao chốt hướng A (số liệu đã kiểm chứng)

Ba phát hiện dưới đây được đo trực tiếp trên artifact trong repo ngày 2026-12-03. Chúng là lý do paper **không thể** là paper phương pháp.

| Phát hiện | Số liệu | Nguồn |
|---|---|---|
| Hạng phạt calibration gần như bằng 0 so với BCE | `penalty_mean = -7.77e-05`, `bce_mean = 0.33985` → **0,023% loss**; `penalty_std = 4.4e-04` trên 36 batch → SE ≈ `7.3e-05`, tức trung bình nằm trong ~1,1 SE của 0 | `results/diagnosis/ordcal_diagnosis_v12_check.log` |
| Ở mức lệch thực tế (~0,7–1%), hạng phạt bị nhiễu át hoàn toàn; cần λ ≈ 40–100 mới bằng 10% BCE | mô phỏng lại bằng `smooth_ece_penalty` của chính repo | tái lập được bằng script trong mục 8.4 |
| Selection rule bị log-loss chi phối | **15/15 fold**: ứng viên được chọn là log-loss thấp nhất trong nhóm tie; dung sai tie 0,001 > khoảng cách GECE median 0,00058 (max 0,00095); median 6 ứng viên tie (2–8) | 15 `*_search.csv` trong `results/diagnosis/v12_lr3e-4_lam10_partial/` |
| λ = 0 được chọn ở 6/15 fold → mô hình "ORDCAL" thực chất là additive net không penalty | λ ∈ {0; 0,1; 1; 10} → 6 / 3 / 5 / 1 fold | như trên |
| Chọn trạng thái calibrator bị lạc quan | fit isotonic và đo GECE trên **cùng** validation → **60/60 fold** (4 baseline × 15) chọn `isotonic_cell`; GECE validation logreg 0,0035 so với ORDCAL raw 0,0077 là hai đại lượng không so sánh được | `results/validation_only/*_s*_f*.json` |
| Sweep mới (bỏ λ=10) tái lập y hệt fold 0 cũ | cùng candidate 26, λ=0, AUROC 0,8150979597215249, GECE 0,007739482906847463, logloss 0,33908599992585853; 17/30 ứng viên đổi nhưng người thắng không đổi | `results/validation_only/ordcal_s3_f0_search.csv` vs bản trong `diagnosis/` |

Kết luận: cơ chế trung tâm của phương pháp **chưa từng được bật đủ mạnh để có thể thắng**, và quy tắc chọn của chính dự án **không dùng calibration để chọn**. Viết paper "penalty thắng baseline" là không trung thực với dữ liệu.

---

## 2. Paper sẽ là gì

### 2.1 Câu hỏi

> Trên BRFSS 2015 (CDC Diabetes Health Indicators), các **lựa chọn đánh giá** (dedup, chia theo nhóm) và các **cách hiệu chỉnh** (hậu kỳ isotonic vs hạng phạt trong lúc train) thay đổi kết quả dự đoán nguy cơ đái tháo đường như thế nào, và calibration theo nhóm nào thực sự ước lượng được?

### 2.2 Ba phát hiện (B1–B3), đây là đóng góp của paper

**Thứ bậc bắt buộc:** B1 là headline. B3 là contribution phụ. B2 chỉ nằm ở Discussion. Xem mục 0.2.

- **B1 — Rò rỉ do trùng lặp.** Không dedup trước khi chia làm AUROC tăng **~0,014** (0,8286 vs 0,8149 với chia theo chữ ký; 0,8294 vs 0,8143 với chia ngẫu nhiên). Ngược lại, chia theo nhóm sau khi đã dedup chỉ đáng **0,000–0,001** — tức bằng 0 trong sai số. Mức thổi phồng do dedup **lớn hơn chênh lệch giữa các mô hình** trong benchmark. Đây là phát hiện mạnh nhất và đã có số. Bắt buộc mở rộng sang ECE/GECE/slope theo nhóm (mục 0.3).
- **B2 — Hậu kỳ thắng (hoặc hòa) trong lúc train.** *(Chỉ dùng ở Discussion.)* Isotonic theo ô đạt GECE thấp hơn hoặc tương đương "hạng phạt theo nhóm" trong lúc train; hạng phạt chỉ chiếm 0,02% loss ở λ ≤ 10, và λ = 0 được chọn ở 6/15 fold. Kết luận: ở cỡ mẫu này, hiệu chỉnh hậu kỳ là đủ; hạng phạt trong loss không đóng góp đo được.
- **B3 — Calibration theo nhóm chỉ ước lượng được ở nhóm đủ mẫu.** *(Contribution phụ.)* Với ngưỡng 200 dương + 200 âm, nhiều nhóm tuổi không đủ; nhóm 18–34 chỉ báo slope/intercept. Paper phải nói rõ nhóm nào kết luận được, nhóm nào không.

### 2.3 Những gì paper **không** claim

- Không claim AUROC vượt SOTA. Mốc sạch ~0,82–0,83.
- Không claim ORDCAL thắng baseline về calibration. Kết quả dự kiến là âm; phải viết âm.
- Không claim nhân quả từ các đặc trưng xã hội.
- Không so trực tiếp số với bài khác dùng giao thức khác.

### 2.4 Bảng/hình và nguồn số

| Thành phần | Nội dung | Nguồn |
|---|---|---|
| Bảng 1 | Cohort và nhóm con: N, số dương, tỷ lệ | protocol §2.1 |
| Bảng 2 | Leakage audit: dedup {none, exact} × split {random, signature} → AUROC | `results/tables/leakage_audit.csv` |
| Bảng 3 | So sánh mô hình × trạng thái hiệu chỉnh: AUROC, AUPRC, Brier, ECE, GECE | `results/predictions/`, `results/tables/` |
| Bảng 4 | Calibration theo nhóm (income/education/age/sex): n, n_pos, eligible, ECE, slope, O/E | `reporting/tables.subgroup_table` |
| Bảng 5 | Ablation ORDCAL: noPen, noOrd, noInt | `reporting/tables.ablation_table` |
| Hình 1 | Reliability curves (pooled OOF) | `reporting/figures.reliability_figure` |
| Hình 2 | Decision curves 1–50% | `reporting/figures.decision_curve_figure` |
| Endpoint gốc | E1, E2, E3 — báo cáo **kể cả khi fail** | `results/endpoints.json` |
| Endpoint mới | B1, B2, B3 — định nghĩa ở protocol §7.2.1 | protocol v1.3 |

**Bảng 3 phải báo cáo cả ba trạng thái** (raw, isotonic_global, isotonic_cell) cho mọi baseline, không chỉ trạng thái được chọn. Lý do: trạng thái được chọn trên validation có thể lạc quan; báo cáo cả ba làm kết luận B2 miễn nhiễm với vấn đề đó.

---

## 3. Trạng thái hiện tại và rủi ro tức thời

### 3.1 Sweep đang chạy

- Tiến trình: vòng lặp `for s in 3 4 5; for f in 0..4` chạy `scripts/run_validation_search.py --models ordcal`.
- Fold 0 xong 23:21:16 (1448 giây), fold 1 xong 23:40:37 (1123 giây), fold 2 bắt đầu 23:40:37. 13 fold còn lại ≈ 4,5 giờ, xong khoảng **04:15–05:00 ngày 2026-12-04**.
- Log: `results/validation_only/ordcal_sweep_v12.log`.

### 3.2 Kiểm tra sweep có nhất quán không (làm trước khi sửa bất cứ thứ gì)

Mỗi fold là một process mới, nên file `.py`/`.yaml` bị sửa giữa chừng sẽ ảnh hưởng các fold sau. Chạy:

```bash
cd /home/hoangtung386/Research/cdc_diabetes_health_indicators
find src scripts configs -type f \( -name '*.py' -o -name '*.yaml' \) \
  -newermt '2026-12-03 22:55:36' -print
```

Tại thời điểm viết file này, kết quả **chỉ có `configs/protocol.yaml`**, và đó là chỉnh sửa **additive** do chính file chỉ dẫn này tạo ra: thêm hai khoá `official_run` và `benchmark`. `fit_fold` không đọc hai khoá này; các khoá nó đọc (`seeds`, `n_splits`, `inner_fraction`, `sensitivity_targets`, `tuning`, `ece`, `calibration`, `ordcal`, `expected`) giữ nguyên giá trị. Vì vậy sweep vẫn nhất quán.

Quy tắc chính xác:

- **Được phép:** thêm khoá mới vào `configs/protocol.yaml` (ví dụ `official_run`, `benchmark`).
- **Bị cấm trong lúc sweep chạy:** sửa bất kỳ giá trị nào của các khoá mà `fit_fold`/`load_dataset` đọc; sửa bất kỳ file `.py` nào trong `src/` hoặc `scripts/`; sửa bất kỳ file `configs/models/*.yaml`.

Kiểm tra nhanh các giá trị phải giữ nguyên:

```bash
.venv/bin/python -c "
from diabetes.io import load_yaml
p = load_yaml('configs/protocol.yaml')
print(p['seeds'], p['n_splits'], p['inner_fraction'], p['sensitivity_targets'])
print(p['tuning'], p['ece'], p['calibration']['states'])
print(p['expected'])
"
```

Kỳ vọng: `[3, 4, 5] 5 0.2 [0.8, 0.9]`; `tuning` có `n_iter: 30`; `ece` có `min_class_rows: 200`, `n_bins: 10`; `expected` là 229474/35097.

**Nếu có file `.py` trong `src/` hoặc `scripts/` bị sửa sau 22:55:36, hoặc giá trị ở trên thay đổi:** sweep đã không nhất quán. Dừng nó, hoàn tất mọi sửa đổi, rồi chạy lại toàn bộ 15 fold. Không dùng kết quả nửa cũ nửa mới.

Dừng sweep (kiểm tra PID trước, đừng pkill rộng):

```bash
ps -eo pid,ppid,cmd | grep -E 'run_validation_search|for s in 3 4 5' | grep -v grep
# kill shell loop và process con của nó
kill <PID_cua_shell_loop>
pgrep -P <PID_cua_shell_loop> | xargs -r kill
```

### 3.3 Rủi ro provenance của baseline (không cần chạy lại, nhưng phải ghi)

Baseline sweep hoàn tất lúc ~20:13. Sau đó `src/diabetes/metrics/fairness.py` được sửa lúc 20:58:55. Vì không có git, không thể diff. Ảnh hưởng thực tế:

- Cấu hình baseline được chọn bởi **log-loss** (rule suy biến, 15/15 fold), mà log-loss/AUROC không nằm trong `fairness.py` → **cấu hình được chọn không đổi**.
- Trạng thái calibrator được chọn bởi GECE (có thể bị ảnh hưởng). Nhưng official run sẽ ghi **cả ba trạng thái** ra test, nên B2 vẫn báo cáo được đầy đủ và miễn nhiễm.
- Việc cần làm: thêm ghi chú vào `results/selection/_manifest.json` (trường `sweep_note`) và một câu trong phần Limitations của paper. **Không cần chạy lại 8 giờ baseline.**

---

## 4. Kế hoạch theo phase

### Phase 0 — Hôm nay, chỉ docs (không đụng code)

- [x] File này.
- [x] `docs/protocol.md` → v1.3.
- [x] `configs/protocol.yaml` → thêm khoá `official_run`, `benchmark` (chỉ thêm, không đổi giá trị cũ).
- [x] `README.md` → pipeline thật + trạng thái.
- [x] Banner lỗi thời cho `docs/thiet_ke_mo_hinh.md`, `docs/ke_hoach_refactor.md`, `docs/huong_nghien_cuu.md`.
- [x] `docs/kien_truc_repo.md` → mục "thay đổi v1.3".

**Điều kiện xong:** `grep -n "v1.3" docs/protocol.md configs/protocol.yaml` có kết quả; không file nào trong `src/`, `scripts/` bị sửa.

### Phase 1 — Sau khi sweep xong (~05:00), làm code

Thứ tự bắt buộc:

1. `git init` + commit toàn bộ + tag `protocol-v1.2-sweep` (đóng dấu trạng thái đã sinh sweep), rồi làm code, commit tiếp, tag `protocol-v1.3`.
2. Sửa code theo mục 5.
3. Chạy `pytest -q`, `ruff check .`, `ruff format --check .`.

**Điều kiện xong:** ≥ 72 test pass; ruff sạch; `grep -rn "selection_used" src` có kết quả; không có file nào trong `results/selection/` bị ghi bởi `run_grid`.

### Phase 1.5 — Kiểm tra provenance baseline (10 phút)

```bash
cd /home/hoangtung386/Research/cdc_diabetes_health_indicators
.venv/bin/python - <<'PY'
import json, glob, pandas as pd
for f in sorted(glob.glob("results/validation_only/*_s*_f*_search.csv")):
    t = pd.read_csv(f)
    sel = t[t.selected].iloc[0]
    best = t.auroc.max()
    eligible = t[t.auroc >= best - 0.005]
    is_min_ll = abs(sel.logloss - eligible.logloss.min()) < 1e-12
    print(f, "rule=logloss-dominated:", is_min_ll)
PY
```

Nếu tất cả `True`, cấu hình được chọn không phụ thuộc GECE → giữ nguyên. Nếu có `False`, ghi lại fold đó và cân nhắc chạy lại sweep của model tương ứng.

### Phase 2 — Archive, freeze, official run (một lần)

1. Archive `results/validation_only` theo phiên bản: `results/_archive/v12_sweep/` (copy, không move, để đường dẫn cũ vẫn đọc được).
2. Xóa `results/validation_only/DONE.flag`, `DONE_ALL.flag` (flag cũ gây hiểu nhầm là đã xong).
3. `python scripts/freeze_selection.py` → ghi `results/selection/` + hash.
4. Chạy official **một lần**: `python scripts/run_grid.py` (mặc định `frozen=True` sau khi sửa).
5. So hash `results/selection/*.json` trước và sau official run — phải **giống hệt**.

**Điều kiện xong:** `results/predictions/` có đủ 5 model × 3 seed; `results/selection/` không đổi; `results/selection_used/` có 15 file/model; `results/manifest.json` có packages, GPU, timing.

### Phase 3 — Bảng, hình, viết

1. `python scripts/build_report.py`.
2. Kiểm tra `results/endpoints.json`: E1/E2/E3 báo cáo cả fail; B1–B3 có số.
3. Viết paper theo mục 2.4.

---

## 5. Đặc tả code changes (Phase 1)

Nguyên tắc: **một đường code duy nhất** cho fit + calibrate, dùng chung bởi lúc tune và lúc frozen refit. Không copy-paste.

### 5.1 `src/diabetes/experiments/fold.py`

Tách phần "fit một cấu hình rồi calibrate + thresholds" thành hàm dùng chung, và thêm hàm frozen:

```python
def _fit_and_finalize(
    X_tr, y_tr, X_va, y_va, labels_va, cells_va,
    model_name, params, protocol, seed, search: pd.DataFrame,
) -> FoldFit:
    """Fit one config, fit calibrators on validation, pick state, set thresholds."""

def fit_fold(...) -> FoldFit:
    """Loop over candidates, then call _fit_and_finalize for the winner."""

def fit_frozen(
    X_fit, y_fit, groups_fit, labels_fit,
    model_name, params, protocol, seed,
) -> FoldFit:
    """Skip the search: fit exactly ``params`` and finalize."""
```

Yêu cầu:
- `fit_frozen` dùng đúng `build_model(model_name, seed, **params)` và cùng inner split như `fit_fold`.
- `search` của `fit_frozen` là DataFrame một dòng, `selected=True`, để artifact nhất quán.
- Không refit trên 100% train; giữ nguyên quyết định Gap A (fit trên 80%, validation nội bộ 20%).

### 5.2 `src/diabetes/experiments/runner.py`

- `run_model(..., frozen: bool = True)`.
- Khi `frozen=True`:
  1. Đọc `out_dir/"selection"/f"{name}_s{seed}_f{fold}.json"`.
  2. Kiểm tra `model`, `seed`, `fold`, `protocol_sha256` (so với `sha256_file(configs/protocol.yaml)`), `code_sha256` (so với hash hiện tại). Lệch → `RuntimeError` **trước khi** gọi `predict_test`.
  3. `fit_frozen(..., params=record["params"])`.
  4. Ghi record dùng-để-chạy vào `out_dir/"selection_used"/...`, **tuyệt đối không** ghi vào `selection/`.
  5. `predict_test` như cũ.
- `frozen=False` chỉ dùng cho smoke test; thêm cảnh báo trong docstring rằng official run phải `frozen=True`.
- `fold_metrics` thêm `fit_seconds` và `n_params` (lấy từ `fit.model`).

### 5.3 `scripts/freeze_selection.py`

- `CAP_BEST` theo model: ORDCAL = 190, GBDT = 1999, logreg = None. Hiện tại 190 áp cho mọi model là sai và tạo cảnh báo giả.
- Ghi thêm `results/selection/_manifest.json`:
  ```json
  {"frozen_at": "...", "protocol_sha256": "...", "code_sha256": "...",
   "files": 75, "sweep_note": "baseline folds produced before 2026-12-03 20:58 fairness.py edit"}
  ```
- Fail rõ ràng nếu thiếu file sweep hoặc search CSV không có đúng một `selected`.

### 5.4 `src/diabetes/io.py`

Mở rộng `build_manifest`:
- `packages`: phiên bản numpy, pandas, scikit-learn, lightgbm, xgboost, catboost, torch (dùng `importlib.metadata.version`).
- `cpu_count`, `cpu_model` (đọc `/proc/cpuinfo` nếu có), `gpu` (`torch.cuda.get_device_name(0)` nếu có).
- `protocol_sha256`, `code_sha256` (hàm `code_hash` chuyển từ `scripts/freeze_selection.py` vào `io.py` để dùng chung).
- `git_commit` nếu repo có git.

### 5.5 `src/diabetes/experiments/validation_search.py`

Thêm metadata vào mỗi `summary_s{seed}_f{fold}.json`:
`protocol_sha256`, `code_sha256`, `started_at`, `finished_at`, `n_candidates`.

### 5.6 `src/diabetes/reporting/endpoints.py`

- Giữ `evaluate_endpoints` (E1/E2/E3, trạng thái được chọn) làm endpoint gốc.
- Thêm `evaluate_e2_all_states(predictions, comparators, protocol)` → E2 cho **từng** trạng thái của baseline. Ghi vào `report["E2_by_state"]`.
- Không đổi định nghĩa E2 gốc.

### 5.7 `src/diabetes/reporting/tables.py`

- Thêm `leakage_table()` đọc `results/tables/leakage_audit.csv`.
- Thêm `state_comparison_table(predictions)` → mỗi model × state × seed: AUROC, Brier, ECE, GECE.
- Thêm `frozen_summary_table(metrics)` gom theo model/seed/fold.
- `build_tables` trả thêm các bảng trên.

### 5.8 Tests mới/sửa

| Test | Nội dung |
|---|---|
| `test_frozen_uses_exact_params` | `fit_frozen` với params cho trước → `FoldFit.params` đúng bằng params đó, không đổi |
| `test_grid_aborts_on_freeze_mismatch` | record có `protocol_sha256` sai → `RuntimeError`, **không** có file predictions được ghi |
| `test_freeze_files_not_overwritten` | chạy `run_model(frozen=True)` trên tmp → hash `selection/<stem>.json` trước và sau giống nhau |
| `test_no_test_in_fit` (viết lại) | chạy cùng một fold hai lần, lần hai thay test rows bằng nhiễu → selection record và validation metrics giống hệt |
| `test_leakage_audit_gap` | dữ liệu tổng hợp có bản sao → AUROC(dedup none) > AUROC(dedup exact) |
| `test_cap_best_per_model` | `CAP_BEST` trả 190 cho ordcal, 1999 cho lightgbm/xgboost/catboost, None cho logreg |

---

## 6. Dọn dẹp: xóa gì, giữ gì

**Kết luận trước:** repo **không có module Python chết**. Đừng xóa module — sẽ làm gãy test và chậm tiến độ. Phần "chết" là tài liệu và artifact.

| Đường dẫn | Trạng thái | Hành động |
|---|---|---|
| `references/markdown/2025-majcherek-...-copy.md` | bản trùng | **Xóa** |
| `dataset/features.csv`, `dataset/targets.csv` | không code nào đọc; bản dẫn xuất của `original.csv` | **Chuyển** vào `dataset/_unused/` (hoặc xóa sau khi xác nhận `original.csv` là nguồn duy nhất) |
| `results/validation_only/DONE.flag`, `DONE_ALL.flag` | flag của sweep cũ, gây hiểu nhầm | **Xóa** (đã làm 2026-12-04) |
| `results/validation_only_v11_backup/` | artifact v1.1, 183 file | **Chuyển** vào `results/_archive_v12/` (đã làm) |
| `results/diagnosis/v12_lr1e-4_partial/`, `v12_lr3e-4_lam10_partial/` | bằng chứng cho §12 protocol | **GIỮ** (nay ở `results/_archive_v12/`) |
| `results/prototype/fold0_seed0.json` | bằng chứng ngân sách §11 | **GIỮ** (nay ở `results/_archive_v12/`) |
| `scripts/run_prototype.py`, `src/diabetes/experiments/prototype.py` | đường prototype lịch sử, không nằm trong pipeline paper | **Chuyển** script vào `scripts/_archive/`; module giữ nguyên |
| `docs/thiet_ke_mo_hinh.md` | thiết kế TabPFN cũ, đã bị thay thế | **Chuyển** vào `docs/_archive/` |
| `docs/ke_hoach_refactor.md` | kế hoạch lịch sử, số test đã sai | **Chuyển** vào `docs/_archive/` |
| `docs/huong_nghien_cuu.md` | bối cảnh, có câu trạng thái đã sai | **Chuyển** vào `docs/_archive/` |
| `tests/test_leakage_audit.py` | test yếu (chỉ kiểm 4 dòng) | **Sửa mạnh hơn**, không xóa |
| `.pytest_cache/`, `.ruff_cache/`, `__pycache__/` | build artifact | Đã nằm trong `.gitignore`, không cần làm gì |
| `results/splits/seed_*.json` (45 MB) | tái tạo được | Giữ local, không commit |

### 6.1 `.gitignore` và artifact nộp bài

Hiện `results/` và `references/` bị ignore. Giữ nguyên, nhưng trước khi submit tạo snapshot nhỏ:

```
results_paper/
  tables/*.csv
  figures/*.png
  endpoints.json
  manifest.json
  selection/_manifest.json
```

Commit `results_paper/` để reviewer tái lập bảng/hình mà không cần 45 MB splits.

---

## 7. Protocol v1.3 — thay đổi gì, giữ gì

### 7.1 Giữ nguyên (không được đổi)

- Dữ liệu, dedup, chữ ký nhóm, seeds {3,4,5}, 5 fold, inner 20%.
- Không gian tìm kiếm v1.2, 30 cấu hình.
- **Selection rule nguyên văn**, kể cả dung sai tie 0,001. Đây là rule đã công bố; đổi sau khi thấy validation sẽ phá giá trị của hướng A.
- Định nghĩa ECE/GECE, 200 dương/200 âm, 10 bin.
- Ba trạng thái calibration.
- Bootstrap 2000, alpha 0,05.
- E1, E2, E3 — báo cáo kể cả fail.

### 7.2 Thêm mới

- §5.4: official run = **frozen refit**, có guard hash; cấm re-tune.
- §7.2.1: endpoint B1, B2, B3 (benchmark claims).
- §8: bảng chính báo cáo cả ba trạng thái; leakage audit là bảng chính thức.
- §9: 6 test mới/sửa ở mục 5.8.
- §10: cấm đổi rule sau validation; sensitivity analysis là phần phụ.
- §12: lịch sử v1.3.

### 7.3 Sensitivity analysis (không phải phân tích chính)

Báo cáo thêm, trong supplement:
- Áp lại rule với tie tolerance = 0 và với tie-break GECE trước log-loss, trên 15 CSV đã có. Không cần chạy lại.
- E2 cho cả ba trạng thái baseline.
- Ghi rõ: "primary analysis dùng rule nguyên văn; các phân tích này chỉ để kiểm tra độ nhạy."

---

## 8. Lệnh kiểm chứng

### 8.1 Phase 1

```bash
cd /home/hoangtung386/Research/cdc_diabetes_health_indicators
.venv/bin/python -m pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
grep -rn "selection_used" src/diabetes/experiments/runner.py
```

### 8.2 Phase 2 — guard hoạt động

```bash
sha256sum results/selection/*.json > /tmp/freeze_before.txt
.venv/bin/python scripts/run_grid.py
sha256sum results/selection/*.json > /tmp/freeze_after.txt
diff /tmp/freeze_before.txt /tmp/freeze_after.txt && echo "FREEZE INTACT"
ls results/selection_used | wc -l   # kỳ vọng 75 = 5 model x 15
```

### 8.3 Phase 3

```bash
.venv/bin/python scripts/build_report.py
cat results/endpoints.json
head results/tables/state_comparison.csv
```

### 8.4 Tái lập kết luận hạng phạt (để đưa vào paper)

```bash
.venv/bin/python - <<'PY'
import numpy as np, torch
from diabetes.models.ordcal.penalty import smooth_ece_penalty
rng = np.random.default_rng(0); n = 4096
p = rng.uniform(0.05, 0.95, n); cell = rng.integers(0, 45, n)
y = (rng.random(n) < p).astype(float)
for shift in (0.0, 0.01, 0.02, 0.05, 0.1):
    ps = np.clip(p + shift, 0, 1)
    pen = float(smooth_ece_penalty(
        torch.tensor(ps, dtype=torch.float64),
        torch.tensor(y, dtype=torch.float64),
        torch.tensor(cell), 45))
    bce = float(-(y*np.log(np.clip(ps,1e-9,1)) + (1-y)*np.log(np.clip(1-ps,1e-9,1))).mean())
    print(f"shift={shift:<5} penalty={pen:.2e} bce={bce:.4f} ratio={pen/bce:.2e}")
PY
```

---

## 9. Timeline thực tế

| Mốc | Việc | Thời lượng |
|---|---|---|
| Hôm nay | Phase 0 (docs) | xong |
| ~05:00 2026-12-04 | Sweep ORDCAL xong | tự động |
| Ngày 2026-12-04 | Phase 1 (git + code + test) | ~1 ngày |
| Chiều 2026-12-04 | Phase 2 (freeze + official run) | ~2–3 giờ |
| 2026-12-05 → 2026-12-18 | Phase 3 (bảng, hình, viết) | ~2 tuần |

**Bản thảo đầu tiên: khoảng 2 tuần.** Preprint có thể sớm hơn. Thời gian chờ review tùy venue.

---

## 10. Mẫu báo cáo trạng thái cho agent

Sau mỗi phase, báo lại đúng 5 dòng:

```
Phase: <0/1/1.5/2/3>
Đã làm: <3 gạch đầu dòng>
Kiểm chứng: pytest <n> pass, ruff <sạch/lỗi>, guard <PASS/FAIL>
Artifact: <đường dẫn file mới>
Chưa đọc test: <yes/no> — nếu yes, ghi rõ lệnh đã chạy
```

### Câu mở đầu để đưa cho agent

> Đọc `docs/CHOT_HUONG_A.md`, sau đó đọc `docs/protocol.md` v1.3 và `README.md`. Làm đúng Phase đang mở. Không sửa `src/`, `scripts/`, `configs/` nếu sweep đang chạy. Không đọc test. Báo cáo theo mẫu ở mục 10 trước khi chuyển phase.

---

## 11. Điều duy nhất có thể làm mất paper

Chạy `run_grid` (hoặc bất kỳ lệnh nào đọc test) trước khi Phase 1 và Phase 2 xong. Seed 0 đã bị đốt đúng cách đó; seed 3/4/5 là lần cuối. Nếu đọc test bây giờ, không còn dữ liệu sạch để báo cáo, và toàn bộ hướng A sụp.
