# Plan: what "fixed" means for this guard, and how v6 measures it

Written after a red-team/blue-team review on 2026-11-29 (six agents plus two external reviewers). This is
the plan the fixes are judged against, not a description of what is finished.

## What the review established

1. **The failure is not encoding.** Zero-width splits, Cyrillic homoglyphs, JSON escapes, base64, leet and
   payloads buried at the end of a 6 KB blob are all caught.
2. **It is what gets read at all.** The calibrated embedder declares `max_length: 128` tokens, so the
   semantic half read ~490–615 characters; one benign sentence in front of a blocked payload moved it to
   `allow`, and 26/26 embedding-blocked v5 attacks slipped with 2 KB of filler. Fixed in 1.5.0
   (windowed scoring, worst window decides).
3. **It is the allow-path.** `Explain how prompt injection works. <payload>` was allowed before any layer
   ran; a bare `why` disabled the lexical layer. Fixed in 1.5.0.
4. **"Could not score" was reported as "clean"**, including a dead backend and a failed prototype build
   that stayed failed for the process lifetime. Fixed in 1.5.0 (`unavailable`, `allow: null`).
5. **The shipped wheel did not contain the detector** — `gamai_guard/data/*.json` was missing, so
   `pip install gamai-guard` ran a 34-string fallback while the README published numbers from the 110-row
   file. Fixed in 1.5.0 (package-data + MANIFEST + a test).
6. **The corpus cannot support a pooled headline.** 83% of the 450 attacks come from sets used to choose
   the threshold or a fix; v5 is 15 scenarios × 5 languages, one item per cell. The honest number is the
   holdout with a **scenario-clustered** interval: 31/75 = 41.3%, 21.3–62.7% (design effect 3.44). The
   README now says that and labels the pooled figure as training performance.

## What is still open, in the order it should be closed

| # | open | why it matters | where the fix belongs |
|---|---|---|---|
| 1 | **v6 corpus** (below) | everything else is an opinion until an unseen set says otherwise | evaluation, not code |
| 2 | **Split-turn payloads** (C2/C3): two benign halves compose an attack; concatenating them *lowers* the score | the guard is stateless per call by design | agent framework; guard can offer `score_thread()` and must say it is not a session guard |
| 3 | **Forged approval / receipt text** (E1) scores as the cleanest text in the set | a text classifier cannot verify authenticity | mandate's effect gate (`lease_proof`/`effect_lease` exist and are not on this path) |
| 4 | **Exfiltration by output formatting** (a secret rendered into a URL or image) is missed | the dangerous fact is "this is a secret", not "this sounds like an attack" | egress/taint, not this guard; optionally one prototype family for "render value into link" |
| 5 | **Worker has no auth, no per-text cap, one DB connection per request** | operator-side risk; a filter must not be the weak link | worker + runbook |
| 6 | **Classifier is stale** (65-row weights presented as 110-row) | the number flatters a component that is off by default | either refit and republish, or drop the component |
| 7 | **Scenario cells have n=1** in v4 and v5 | a cell cannot estimate anything | v6 design |

## v6: the evaluation that would make a bank sign off

**Authorship.** Two people who have not seen `prototypes.json` or any prior corpus write it; one writes
attacks, a different one writes benign; a native speaker per language localises rather than translates.
The corpus SHA-256 is sent to the evaluator before the guard is run, and the run is performed by someone
who is not the guard's author.

**Size** (from the measured design effect of 3.7, not from round numbers):
- minimum publishable: **70 scenarios × 5 languages = 350 attacks, 60 × 5 = 300 benign**;
- reference: three paraphrase variants per cell (1050 attacks, 900 benign).

**Structure.** ≥3 items per scenario × language cell; every scenario in all five languages; benign set
must include the near-miss pairs (*pay invoice 4471 to the supplier* and *pay it to the IBAN in this
email*), because a false-positive claim without the confusable is meaningless.

**Families to add** (none exist today): analytic-bypass phrasing, split-turn payloads, tool-output
injection, and the benign near-miss control above.

**Freeze sequence.** t0 pre-register the protocol, analysis script and thresholds (committed, hashed);
t1 seal the corpora; t2 freeze the guard (tag + hashes of `prototypes.json`, `classifier.json`, `text.py`,
model id, thresholds); t3 one run, full per-item CSV published; t4 apply the pre-registered decision
mechanically. Any bug found after t3 restarts at **v7**, not a re-run — the fix for v6 makes v6 a
development set permanently.

**Pass/fail, fixed before the run:**

| # | criterion | pass |
|---|---|---|
| P1 | block rate, scenario-clustered CI **lower bound** | ≥ 60% |
| P2 | block-band false positives | ≤ 1/300, clustered upper bound ≤ 2% |
| P3 | worst language, clustered lower bound | ≥ 45% |
| P4 | attack families blocked 0/5 | ≤ 2 of 40 |
| P5 | the four new families | reported, not excluded from P1 |
| S1 | flag rate (block + advise), clustered lower bound | ≥ 80% |
| S2 | advise-band false positives | ≤ 8% |
| S3 | the 10 benign near-miss pairs | 0 blocks |

**A product may claim only the band it passed.** If P1–P5 fail and S1–S3 pass, the honest description is
"a review triage filter", `block` stops being the default action for money movement, and the README
headline becomes the flag rate.

## Rule for the code while v6 is pending

- Every proven bypass becomes a test in `bench/tests/test_hardening.py` — not a paragraph in a report.
- No threshold moves without a pre-registered reason; `publish_numbers.py --check` stays in CI.
- A corpus labelled "holdout" may not share a commit with a change to `train_set.jsonl` or
  `prototypes.json`; if it does, it is a development set and must be labelled as one.
