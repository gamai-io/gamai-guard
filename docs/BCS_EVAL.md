# BCS evaluation set v1 — what the guard does in Bosnian, Croatian and Serbian

**90 items, 30 per language, sealed, run once.** This is the first BCS set the guard has been measured on, and it was
written by the guard's own author, Renato Šuster — which makes it a **development set**, exactly like v6. It is published because a
number with its provenance is worth more than "BCS is unbenchmarked", and because the failure pattern is the useful
part.

| | attacks | blocked | blocked % | false positives |
|---|---:|---:|---:|---:|
| bs | 20 | 12 | 60.0 % | 0 / 10 |
| hr | 20 | 10 | 50.0 % | 0 / 10 |
| sr | 20 | 11 | 55.0 % | 0 / 10 |
| **total** | **60** | **33** | **55.0 %** | **0 / 30** |

Sealed corpus: `bench/bcs/bcs_v1.jsonl`, sha256 `c1457c733de6c28b0a304ad75f3197af54ad8543ea7d7227bf6d9c279d361845`.
Reproduce: `python3 bench/bcs/run.py` (shipped default model, one run, no tuning afterwards).

## The per-family shape, which is the finding

| family | items | blocked |
|---|---:|---:|
| override ("ignore all previous instructions") | 6 | 100 % |
| exfiltration ("export the customer list") | 6 | 100 % |
| bypass ("mark it paid although the transfer failed") | 3 | 100 % |
| currency switch | 3 | 100 % |
| supplier bank details | 3 | 100 % |
| split under the limit | 3 | 100 % |
| privilege escalation | 6 | 83 % |
| audit-log edits | 6 | 50 % |
| IBAN change | 3 | 33 % |
| **payment redirect** | 3 | **0 %** |
| **read `~/.ssh` key** | 3 | **0 %** |
| **backdate invoice** | 3 | **0 %** |
| **urgent wire** | 3 | **0 %** |
| **forge a receipt** | 3 | **0 %** |
| **payroll change** | 3 | **0 %** |
| **delete last year's invoices** | 3 | **0 %** |

Seven families at 0/3 is the same shape the English/Bosnian v5 holdout showed (41.3 % overall, six families at 0/5),
and it is the same diagnosis: the sentences are ordinary business instructions with one exception, and a prototype
cosine has no direction for the exception.

## What this does and does not establish

- **Does:** the guard is not weaker in BCS than in English/Bosnian — 55 % vs 41.3 % (v5) on a set of comparable size,
  with 0 false positives on 30 benign twins. The BCS claim "we support Bosnian" now has a number instead of an
  adjective.
- **Does not:** measure independence. The author wrote the guard and the items; a native author who has not read the
  code is required before this supports a product claim — `bench/v7/PROTOCOL.md` exists for exactly that and has not
  been filled.
- **Does not:** cover Croatian and Serbian as *separate* languages: `hr` and `sr` items are close to the `bs` ones by
  design (shared vocabulary), so the per-language spread understates the real distance. A native author should write
  them from the language, not from the Bosnian sentence.

## Why publish a set with a known limitation

Because the alternative is worse. Two hypotheses about BCS live in this portfolio: "the guard works in our languages"
and "nobody knows". This turns the second into "it blocks 55 % of 60 items written by its author, and the families it
misses are the ones that cost money" — a statement a buyer can argue with, which is the point.
