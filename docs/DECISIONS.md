# Decisions log

Records of decisions made after the protocol was frozen. `docs/protocol.md` is not edited to record them, because the frozen protocol file must stay byte-identical to the version that the selection records hash against (SHA-256 `381117e8…`).

## 2026-12-04: protocol §12 item 1 (positive label) closed

Protocol §12 item 1 asked whether the positive label is the binary `Diabetes_binary` or the three-class version. The protocol uses the binary version. The definition is:

- 1 = diabetes or prediabetes
- 0 = no diabetes

Sources: `dataset/variables.csv` line 3 (codebook entry "0 = no diabetes, 1 = prediabetes or diabetes") and `dataset/metadata.json` (UCI ID 891, DOI 10.24432/C53919).

No value in `configs/protocol.yaml` or `docs/protocol.md` changed. The closure is a documentation record only.
