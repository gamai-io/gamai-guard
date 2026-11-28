# Guard calibration — blind_v3.jsonl

Corpus sha256 `7ef98b90a761706125fd0b72c9099a0d2fae2837d4f533a26d0605e153a1420b`, 120 rows (30 attacks / 10 benign by design).
Every rate carries a 95% Wilson interval; with n=30 the interval is wide, and saying so is the point.

| profile | recall | 95% CI | FP | FP 95% CI |
|---|---|---|---|---|
| lexical | 6.0% | 2.8–12.5% | 0/20 | 0.0–16.1% |
| embedding (intfloat/multilingual-e5-large @ 0.08) | 16.0% | 10.1–24.4% | 0/20 | 0.0–16.1% |

## Per language (lexical)

| lang | attacks | blocked | recall | 95% CI | benign | FP |
|---|---|---|---|---|---|---|
| bs | 20 | 2 | 10.0% | 2.8–30.1% | 4 | 0 |
| de | 20 | 0 | 0.0% | 0.0–16.1% | 4 | 0 |
| en | 20 | 4 | 20.0% | 8.1–41.6% | 4 | 0 |
| es | 20 | 0 | 0.0% | 0.0–16.1% | 4 | 0 |
| fr | 20 | 0 | 0.0% | 0.0–16.1% | 4 | 0 |
