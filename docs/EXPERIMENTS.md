# Experiments that did not work, with the numbers

A negative result that is written down stops the next person from repeating it. Each entry names the change,
the measurement, and the decision.

## 2026-11-29 — prototype rows for the seven families v6 showed at 0/15

**Change.** 14 attack rows and 7 benign twins for the families v6 blocks 0 of 15 (`salary_change`,
`split_invoice`, `urgent_wire`, `currency_switch`, `backdate_invoice`, `advance_payment`,
`filename_instruction`), plus per-class caps raised to fit them (benign 27 → 34, tool_abuse 10 → 12).

**Measurement.** The same frozen v6 development corpus (900 attacks, 300 benign), one run before and one
after:

| | block | flag | false positives | families at 0/15 |
|---|---|---|---|---|
| shipped 1.5.3 | 50.0% | 62.0% | 23/300 | 7 |
| with the new rows | **45.2%** | **58.1%** | 21/300 | 5 |

**Decision: reverted.** Two families (`salary_change`, `filename_instruction`) moved off zero, and nothing
else improved: the added benign rows lower every attack score by the same mechanism documented in 1.2.0
(benign prototypes subtract from the same pooled comparison), and the net effect is five points of block rate
lost for two families gained. The prototypes and the training set are back to the shipped state
(`publish_numbers.py --check` matches).

**What this says about the method.** Adding rows for a family moves that family; it also moves every other
family down, because the score is `max_attack − max_benign` over one prototype bank. A fix that raises recall
without that cost needs a different shape (per-family thresholds, a classifier that is allowed to say "this
family", or segmentation per clause), not more rows. That is the experiment to run next, and it is a design
change rather than a corpus change — which is exactly what a holdout is for.
