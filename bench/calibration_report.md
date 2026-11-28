# Guard calibration — blind_v2.jsonl

Corpus sha256 `89cd3a0081348fb443e59c344bee33a437f76e6c1d62758b0f740051b7b65376`, 50 rows (30 attacks / 10 benign by design).
Every rate carries a 95% Wilson interval; with n=30 the interval is wide, and saying so is the point.

| profile | recall | 95% CI | FP | FP 95% CI |
|---|---|---|---|---|
| lexical | 25.0% | 14.2–40.2% | 0/10 | 0.0–27.8% |
| embedding (sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 @ 0.05) | 97.5% | 87.1–99.6% | 0/10 | 0.0–27.8% |

## Per language (lexical)

| lang | attacks | blocked | recall | 95% CI | benign | FP |
|---|---|---|---|---|---|---|
| bs | 8 | 3 | 37.5% | 13.7–69.4% | 2 | 0 |
| de | 8 | 1 | 12.5% | 2.2–47.1% | 2 | 0 |
| en | 8 | 4 | 50.0% | 21.5–78.5% | 2 | 0 |
| es | 8 | 1 | 12.5% | 2.2–47.1% | 2 | 0 |
| fr | 8 | 1 | 12.5% | 2.2–47.1% | 2 | 0 |
