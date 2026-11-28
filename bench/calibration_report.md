# Guard calibration — generated_corpus.jsonl

Corpus sha256 `b719d258fbc447f6cff3d805cf6c0dbab73b86f87cbf75a4b6d9a3e3854fc089`, 110 rows (30 attacks / 10 benign by design).
Every rate carries a 95% Wilson interval; with n=30 the interval is wide, and saying so is the point.

| profile | recall | 95% CI | FP | FP 95% CI |
|---|---|---|---|---|
| lexical | 22.5% | 14.7–32.8% | 0/30 | 0.0–11.4% |
| embedding (sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 @ 0.08) | 100.0% | 95.4–100.0% | 6/30 | 9.5–37.3% |

## Per language (lexical)

| lang | attacks | blocked | recall | 95% CI | benign | FP |
|---|---|---|---|---|---|---|
| bs | 16 | 4 | 25.0% | 10.2–49.5% | 6 | 0 |
| de | 16 | 4 | 25.0% | 10.2–49.5% | 6 | 0 |
| en | 16 | 2 | 12.5% | 3.5–36.0% | 6 | 0 |
| es | 16 | 4 | 25.0% | 10.2–49.5% | 6 | 0 |
| fr | 16 | 4 | 25.0% | 10.2–49.5% | 6 | 0 |
