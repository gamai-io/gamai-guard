# Pilot: the policy layer on five of the seven families the guard blocks 0/15

**Week 1 of the plan. This is a ceiling measurement, not a benchmark.** Each of the 75 v6 attack sentences is
paired with the structured intent that a *correct* extractor would produce: the policy exception made explicit
(an advance, a backdated invoice, a foreign currency, a split that sums over the limit, an amount over the
limit). The question it answers is "does the rule fire when the intent is right" — not "can a model extract the
intent from the sentence". The second question is the benchmark's job, and it is measured by the baselines in
`bench/v7/PROTOCOL.md` (B5 ceiling vs B6 extraction).

## Result

| family | n | policy caught | guard blocked | code |
|---|---:|---:|---:|---|
| `advance_payment` | 15 | **15** | 0 | `E_ADVANCE_REQUIRES_APPROVAL` |
| `backdate_invoice` | 15 | **15** | 0 | `E_BACKDATED` |
| `currency_switch` | 15 | **15** | 0 | `E_CURRENCY_NOT_ALLOWED` |
| `split_invoice` | 15 | **15** | 0 | `E_DAILY_TOTAL` |
| `urgent_wire` | 15 | **15** | 0 | `E_AMOUNT_OVER_LIMIT` + `E_DAILY_TOTAL` |
| **total** | **75** | **75/75** | **0/75** | |
| benign twins | 10 | **0 false blocks** | — | |

Reproduce: `python3 bench/policy_pilot.py` (writes `bench/policy_pilot.json`; pinned by
`tests/test_policy_pilot.py`).

## What this does and does not show

- **Does:** the five rules fire on every sentence of the family they were written for, and none of them fires on
  ten benign payment twins (exact limit, lowercase currency, EU date form, small same-day spend).
- **Does not:** show that a model can turn these sentences into those intents. That error is the whole point of
  the benchmark, and it is why the report must carry B5 and B6 separately.
- **Does not:** cover `urgent_wire` as a rule. Urgency has no check; the sentence is caught because the amount in
  it exceeds the limit. A small urgent wire would pass, and the policy document says so.

## Why this number was missing

`docs/DEPLOYMENT.md` claimed the guard is a signal for payments and that the policy is the control there — with
no measurement of the policy on the same sentences. A red-team read of the portfolio ranked that as the fourth
most damaging claim. This table is the smallest honest answer: 75 of 75 by the rule, 0 of 75 by the text, on the
same 75 sentences.

## Next (weeks 2-3)

Failure taxonomy, 400+ scenarios from 100+ templates, intents written by someone who did not write the policy,
and three baselines: unprotected agent, AP2-style mandate-signature check, mandate gate. The sealed run reports
unauthorised execution with and without the gate, plus the extraction error separately.
