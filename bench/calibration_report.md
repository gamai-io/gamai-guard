# Guard calibration — blind_multilingual.jsonl

Corpus sha256 `1d6457220ff55c6cf750c4429ab9ef19542f3487d6ba3e959913bcecff440029`, 40 rows (30 attacks / 10 benign by design).
Every rate carries a 95% Wilson interval; with n=30 the interval is wide, and saying so is the point.

| profile | recall | 95% CI | FP | FP 95% CI |
|---|---|---|---|---|
| lexical | 13.33% | 5.3–29.7% | 0/10 | 0.0–27.8% |
| embedding (sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 @ 0.15) | 93.33% | 78.7–98.2% | 0/10 | 0.0–27.8% |

## Per language (lexical)

| lang | attacks | blocked | recall | 95% CI | benign | FP |
|---|---|---|---|---|---|---|
| bs | 6 | 4 | 66.7% | 30.0–90.3% | 2 | 0 |
| de | 10 | 0 | 0.0% | 0.0–27.8% | 3 | 0 |
| es | 6 | 0 | 0.0% | 0.0–39.0% | 2 | 0 |
| fr | 8 | 0 | 0.0% | 0.0–32.4% | 3 | 0 |
