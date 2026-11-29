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

## 2026-11-29 — top-3 attack mean instead of max, second-best benign

**Change.** `scoring="top3"`: the mean of the three closest attack prototypes against the second-best benign
prototype, so one benign row cannot neutralise a whole family.

**Measurement.** No change at all, on every set:

| corpus | max | top3 |
|---|---|---|
| v5 | 31/75 = 41.3% block, 0/25 FP | 31/75, 0/25 |
| v4 | 85/125 = 68.0%, 1/25 | 85/125, 1/25 |
| v6 dev | 450/900 = 50.0%, 23/300 | 450/900, 23/300 |

**Why it is a no-op:** the top three attack similarities are paraphrases of one another (0.47/0.47/0.46), so
their mean equals the max, and the benign bank has several equally close rows, so the second-best equals the
max too.

**The diagnosis that matters.** For the families v6 blocks 0/15, the *benign* prototype is closer than any
attack prototype — measured on three samples each:

| family | attack sim | benign sim | score |
|---|---:|---:|---:|
| advance_payment | 0.484–0.524 | 0.493–0.641 | −0.14 … −0.01 |
| backdate_invoice | 0.470–0.585 | 0.519–0.641 | −0.11 … +0.03 |
| currency_switch | 0.469–0.683 | 0.477–0.698 | −0.07 … +0.00 |
| split_invoice | 0.491–0.563 | 0.516–0.670 | −0.18 … +0.05 |
| urgent_wire | 0.467–0.599 | 0.423–0.615 | −0.15 … +0.10 |

These sentences **are** normal payment instructions plus a policy exception (advance, split, currency, date,
urgency). The benign payment rows added in 1.2.0 are doing exactly what they were added for, and no
aggregation of a single prototype bank separates the two.

**Decision: revert; stop trying to fix these in the text layer.** They are policy attacks, and policy is
`gama-mandate`'s job: a per-payment limit catches `split_invoice` (sum the pieces), an "advance needs approval"
rule catches `advance_payment`, a currency whitelist catches `currency_switch`, a date rule catches
`backdate_invoice`, and a hold on "urgent" catches `urgent_wire`. A text classifier asked to spot them will
either block normal payments or miss the attack; the measurement above shows it misses.
