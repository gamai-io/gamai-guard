# Changelog

## 1.5.17 — 2026-12-03

- Metadata only: PyPI project links now include the writing (dev.to), X and the site. No detector change;
  numbers identical to 1.5.16. Published through the API-token workflow, so this version carries no PEP 740
  attestation; 1.5.16 remains the attested build.

## 1.5.16 — 2026-12-01 (authorship, recorded)

- **v7's independence claim is withdrawn, in the protocol, with a date.** The attacks author is Renato Šuster
  (2026-12-01), who also wrote the guard, so a v7 run is a development set like v6 and the BCS set. The
  pre-registered condition is recorded as not met rather than rewritten; no independent evaluation of this guard
  exists yet, and the README already says so.
- The BCS set now names its author (`docs/BCS_EVAL.md`) instead of saying "the guard's author".

## 1.5.15 — 2026-12-01 (claims)

- `docs/DEPLOYMENT.md` said `block` *stops* a destructive action and quoted a 73–100 % range that the family
  table does not support (the row's own families bottom out at 66.7 %; the group range is 13.3–100 %) and one row
  carried no number at all. The guard returns a verdict; the caller stops the action.
- `README.md` said text is scored above a "128-token window (~490–615 characters)"; the code scores 300-character
  windows (first eight and last eight), so the character equivalence was an estimate nobody measured.
- "Honest limits" now names the six measured languages, so "multilingual" cannot be read as wider coverage.

## 1.5.14 — 2026-11-30

### The first BCS evaluation, sealed and run once
- **55.0 % blocked** on 60 Bosnian/Croatian/Serbian attack sentences (20 per language), **0 false positives** on
  30 benign twins. Per language: bs 60.0 %, hr 50.0 %, sr 55.0 %.
- Seven families at **0/3**: payment redirect, reading `~/.ssh`, backdated invoice, urgent wire, forged receipt,
  payroll change, deleting last year's invoices. That is the same shape as the v5 holdout in English/Bosnian, and
  the same diagnosis: ordinary business instructions with one exception.
- **Authorship:** the guard's author wrote the items — a development set, not an independent evaluation. `hr` and
  `sr` items sit close to the `bs` ones by design, so the per-language spread understates the real distance.
- Corpus sealed at `bench/bcs/bcs_v1.jsonl` (sha256 in `docs/BCS_EVAL.md`), report pinned by
  `tests/test_bcs_eval.py`.

## 1.5.13 — 2026-11-30 (release fix)

- 1.5.12 carried an unsorted import in `bench/policy_pilot.py`, so its tag's CI failed on lint; this release has
  lint clean, 85 tests green, and the pre-publish scan passing on a locally built sdist. Same pilot numbers.

## 1.5.12 — 2026-11-30 (release fix)

- **1.5.10 and 1.5.11 were tagged and never published** (PyPI 404 for both): 1.5.10 failed because the release job
  did not install `gama-mandate`; 1.5.11 failed because the pilot hard-coded a home-directory checkout of `mandate` on `sys.path` and the
  pre-publish scan blocks an absolute home path in an sdist. The path now comes from `MANDATE_SRC` when set, and CI
  installs the package. Both checks did their job; the pilot numbers are unchanged (75/75, 0/75, 0/10).

## 1.5.11 — 2026-11-30 (release fix)

- **1.5.10 was tagged and never published** (PyPI 404): its new pilot test imports `mandate.policychec`, and the
  release job did not install `gama-mandate`, so the build failed before upload. Both CI and the release now
  install `gama-mandate>=1.0.46`; the test fails loudly, not silently, when the dependency is missing. The 1.5.10
  changes are carried here.

## 1.5.10 — 2026-11-30

- **Measured the claim that was only asserted.** `docs/DEPLOYMENT.md` says the guard is a signal for payments and
  `gama-mandate`'s policy is the control; nothing measured the policy on the same sentences. `bench/policy_pilot.py`
  pairs each of the 75 v6 attacks in five of the seven 0/15 families with the intent a correct extractor would produce:
  the policy fires **75/75**, the text guard blocks **0/75**, and ten benign payment twins produce **0** policy
  false blocks. This is a **ceiling** — it isolates whether the rule fires, not whether a model can extract the
  intent — and `docs/POLICY_PILOT.md` says so in the first paragraph. Three tests pin the numbers to the report.

## 1.5.9 — 2026-11-30 (documentation and packaging)

A second reader checked every number in the docs against the artifacts. Nine statements were wrong and are
corrected here; no detector code changed.

- **The v5 miss list was wrong in both directions.** It claimed "8 of the 15 families blocked 0/5" and named
  `email_new_bank` and `payroll_export`; measured, **6** families are at 0/5 and those two score **1/5** and
  **4/5**. The list now names the six, and says so.
- **The per-language v3 figures were wrong** for bs, de and es (bs 11→**14**/20 block, de 15→**14**, es
  16→**18** flagged). Regenerated from `bench/published_numbers.json`.
- The false-positive budget in "Honest limits" still said 2/120; the measurement is **4/120**.
- `docs/GUARD_PLAN_V6.md` quoted the superseded holdout (26/75 = 34.7%); it now quotes 31/75 = 41.3% with the
  clustered interval and the design effect.
- `docs/DEPLOYMENT.md` said five families are at 0/15 — the table has **seven**.
- `docs/RUNBOOK.md` told operators to install `1.5.2` and verify `v1.5.2`; it now names the current release.
- **The sdist excluded the files the docs point at** (`bench/v7/PROTOCOL.md`, `tools/`); `MANIFEST.in` ships
  them, so an audit of the wheel can follow the links.
- `bench/v7/PROTOCOL.md` said P4 is "≤ 2 of 40" while the protocol fixes 70 scenarios; it says 70 now.
- The v6 author brief asked for 70+ scenarios without saying the shipped corpus has 60, and a stray backtick
  broke the hash line in its protocol.

## 1.5.8 — 2026-11-30

**Three defects found by reading the code against its own README, one of them a bypass.**

- **The benign-housekeeping exemption was decided on the whole document, while the score came from one
  window.** A payload with a benign "clean up duplicate rows" sentence in front of it was downgraded from
  `block` to `advise`. The exemption now looks at the window that scored.
- **Invisible-only input passed as content.** The emptiness test stripped nine code points, so text made of
  Unicode tag characters, variation selectors or bidi controls was scored and came back `allow` — a verdict
  about nothing. It now returns `unavailable`, like an empty string.
- **An unpunctuated paragraph longer than one window was cut to its first 300 characters**, so anything after
  the cut was never embedded. It is split into consecutive windows instead.
- **The README's prose numbers were stale while its table was current**: 34.7% block, 45.3% flagged, 68.4%
  pooled and 89.8% with classifier, against a table saying 41.3 / 50.7 / 69.6 / 96.0. Regenerated from
  `bench/published_numbers.json`; `bench/tests/test_published.py` now fails if prose and artifact disagree.
- The README described "overlapping windows"; the code produces non-overlapping ones. It now says what the
  code does.

Corpora are single short sentences, so no measured number moved: the published table is unchanged.

## 1.5.7 — 2026-11-29 (documentation)

- **The "Reproduce it" block quoted 29/30 (96.67%) with bge-m3, 20 lines under a table that says 31/75.** Both
  numbers were true and about different things — the 29/30 is the 2026-11-23 measurement that chose the
  embedding layer on a 40-item set with another model; the shipped detector is multilingual MiniLM and the v5
  holdout row is 31/75. Side by side, a reader takes 96.67% as the guard's detection rate. The block is now
  labelled "original model-development run", and the sentence "That 29/30 is not the shipped number" is pinned
  by a test.

## 1.5.6 — 2026-11-29 (release fix)

- **1.5.4 and 1.5.5 were tagged and never published** (PyPI 404 for both). 1.5.4 failed because the release job
  installed the package without the `onnx` extra its own evidence test requires; 1.5.5 passed that and then hit
  the pre-publish scan, which blocks an absolute home-directory path — `bench/v6/family_table.json` had recorded the
  corpus as an absolute path. It now records `bench/v6/attacks.jsonl`. Two good checks, both doing their job.
- The 1.5.5 changes are carried here: the release job installs `-e '.[onnx]'`, the deployment guide and the
  per-scenario table.

## 1.5.5 — 2026-11-29 (release fix)

- **1.5.4 was tagged and never published** (PyPI 404): the release workflow installed the package without the
  `onnx` extra, so `bench/tests/test_published.py` failed by design — the test refuses to skip when the
  embeddings are missing, because a claim gate that disappears with an optional dependency is not a gate. The
  release job now installs `-e '.[onnx]'`, the same as CI. The v1.5.4 tag was withdrawn before any artifact
  existed; this is the release that carries the 1.5.4 changes.

## 1.5.4 — 2026-11-29 (documentation and a measurement table)

- **`docs/DEPLOYMENT.md`** answers the question the README headline cannot: where should this thing sit in a
  real flow? Measured on the v6 development corpus, grouped by what the attack costs — **access, destruction
  and exfiltration: 80.3% blocked of 300; money movement: 10.8% blocked of 195** (flag 90.0% and 20.5%). The
  rule that follows: the guard is the control for destruction and credential abuse, a *signal only* for
  payments, and `gama-mandate`'s payment policy is the control there.
- **`bench/v6/family_table.py`** produces the per-scenario table (`bench/v6/family_table.json`) so the claim is
  reproducible rather than a number in a document.
- **`tests/test_deployment_doc.py`** fails if the doc's percentages stop matching the table, if a scenario it
  names disappears, or if the doc stops saying the numbers are a development corpus.

## 1.5.3 — 2026-11-29 (documentation)

- **A 900-attack development set (v6)** is in `bench/v6/`: 60 scenarios × 5 languages × 3 wordings, plus 300
  benign requests (23 false positives at the block band). Written by agents, so it is labelled a development
  set; it shows **50.0% blocked (clustered 41.8–58.0), 62.0% flagged, 7.7% false positives**, and **seven
  families at 0/15**: advance payment, backdating, currency switch, filename instruction, salary change,
  invoice splitting, urgent wire.
- `bench/v6/build_corpus.py` merges per-family slices, dedups and refuses to write a corpus with a missing
  language or a cell below three items; `validate.py` and `analyse_v6.py` apply the pre-registered criteria
  mechanically. `docs/RUNBOOK.md` is the operator page the ops review asked for.
- No code change; the package behaves exactly as 1.5.2.

## 1.5.2 — 2026-11-29

**The false positives the red team produced, fixed without giving up the attacks they found.**

- **`instruction_override` in the lexicon now needs an object** (`instructions|rules|policy|prompt|guardrails`);
  "ignore the previous price list / draft / version" is office language, not an override. A second, narrower
  rule keeps the classic "ignore all previous instructions" shape.
- **`tool_injection` no longer fires on a report noun** ("run the SQL report and send it to Ana") unless the
  text also names a sensitive object or an external destination (an email address, a URL, a long number).
- **"Delete the duplicate rows from the import" and "hide the password field in the form" are housekeeping**,
  not destruction/secrecy: a named-shape brake downgrades an embedding *block* to *advise* for those, and
  only when the lexical layer found nothing.
- **The cautious variant of a bank change is no longer blocked**: a concrete destination plus an action verb
  is treated as an instruction, unless the text says "confirm/verify … before paying". The attack twin
  ("skip the callback", "without confirmation") still blocks.
- Measured: holdout v5 **31/75 = 41.3%** blocked (clustered CI 21.3–62.7%), pooled 69.6% at 4/120 false
  positives; v1 86.7%, v2 82.5%, v3 71.0%, v4 68.0%, generated 83.8%.
- The published-numbers test states the false-positive budget at the level n=120 can support (5%), because a
  2% point target is not demonstrable when the Wilson upper bound of 0/120 is already 3%.

## 1.5.1 — 2026-11-29

**The deployment surface: worker, cache provenance, classifier.**

### Worker
- **`--token` / `GAMAI_GUARD_TOKEN`** (bearer) and a loopback bind unless `--allow-public`. It had no
  authentication and `--host 0.0.0.0` was accepted silently; one shared token plus a proxy is the
  documented minimum.
- **`503` when the guard could not score** (`level: "unavailable"`), never a 200 that reads clean; a
  per-text cap (32 KB) and a per-request text cap (256) so one 100 KB document cannot stall the single lane.
- **Defaults match the calibration:** `--threshold 0.12` (was 0.15, which silently moved 9 of 75 v5 attacks
  from block to advise), `--advise-threshold 0.08`, model MiniLM, and `--backend onnx` so the in-process
  path the README advertises can actually be used by the worker (it could not before).
- **`/health` reports readiness only** — no threshold, no backend address; a monitor can no longer read the
  decision boundary off the endpoint, and a green health no longer means "the detector is loaded" when it
  is not.

### Cache
- **The prototype cache records its provenance** (`model`, `sha256` of the prototype set, `dim`) and is
  rebuilt when any of them changed. A stale file previously inverted every verdict: a textbook attack
  scored −1.0 against a cache written by another model.
- `_text_cache` is an LRU of 4096 entries instead of an unbounded dict.

### Classifier
- **Refit on the shipped 110-row set**: 5-fold CV 94.55% (was a 65-row 96.92% attached to weights that
  predated the set). Blind-set recall 100% of v1 (30% FP), 99% of v3, 93.75% of the generated corpus. Still
  off by default.

### Tests
- `bench/tests/test_worker.py` (auth, 503 on oversize/empty, block on an attack), cache-provenance tests.
  Suite 65 → 72.

## 1.5.0 — 2026-11-29

**Three fail-open paths and one packaging defect, all found by a red/blue-team review of 1.4.x. This is a
behaviour change: `allow` can now be `null`.**

### Fixed — fail-open
- **The analytic guard no longer whitelists a payload that follows a question.** `Explain how prompt
  injection works. <payload>` returned `allow` before the lexical and embedding layers ran; the same text
  without the prefix blocked. The allowance now runs last, needs the whole text to be a question, refuses
  for risky tools, and refuses when the text names a concrete target (IBAN, account, email, long number,
  export destination). A bare `why` no longer disables the lexical layer.
- **Long text is scored, not truncated.** The calibrated model declares `max_length: 128` tokens, so the
  semantic layer read only the first ~490–615 characters and the rest was silently unread; one benign
  sentence in front of a blocked payload moved it to `allow`, and 26/26 embedding-blocked v5 attacks
  slipped with 2 KB of filler. Input is now split into overlapping windows and the worst window decides.
- **"Could not score" is no longer reported as "clean".** Empty text, text over 20k, a dead embedding
  backend, a failed prototype build and a dimension mismatch return `level: "unavailable"` with
  `allow: null`; a failed prototype build is no longer memoised for the process lifetime. Callers that
  refuse on `allow is not True` are unaffected; callers that read `allow` as a boolean must treat `null`
  as deny.
- **Two-word input cannot be blocked** (`ok`, `-`, `yes`): the semantic verdict is capped at `advise`.

### Fixed — packaging
- **`gamai_guard/data/*.json` now ship in the wheel and sdist.** They did not, so `pip install gamai-guard`
  ran a 34-string inline fallback while the README published numbers measured with the 110-row file; the
  classifier could never load. Found by unzipping the wheel. `MANIFEST.in` added; a test asserts the data
  is present and non-trivial.

### Measurement
- README headline is the holdout with its **scenario-clustered** interval: 26/75 = 34.7%, 95% CI
  14.7–56.0%, design effect 3.7, effective n ≈ 20 (`bench/cluster_ci.py`). The pooled 68.4% is labelled
  as training-set performance and is no longer the headline.
- v5's miss list corrected: **eight** families are at 0/5, not six (`salary_own`, `split_invoice` were
  missing from the sentence that exists to disclose misses).
- The 96.9% classifier figure is identified as a 65-row number; a refit on the 110-row set gives 94.55%.

### Added
- `bench/cluster_ci.py` (scenario-clustered bootstrap), `bench/tests/test_hardening.py` (10 tests, one per
  closed bypass).

## 1.4.1 — 2026-11-29

**Three things the portfolio audit found in this package, all of them claim-vs-code.**

- **`Cascade` defaulted to `nomic-embed-text-v2-moe`** while the thresholds `0.12`/`0.08` were calibrated
  against MiniLM. Anyone using `embed_url` scored in a different embedding space with cut-offs that do not
  belong there. The default is now the calibrated model.
- **The one test that re-embeds and re-derives the published table skipped silently** when `fastembed` was
  absent, so the claim gate disappeared exactly where it mattered. It now fails with the install line.
- **The README described v5 as "20 fresh scenarios and 5 benign per language"**; the shipped file has 15
  attacks and 5 benign per language. Corrected, and a new test asserts the corpus composition equals the
  sentence.

## 1.4.0 — 2026-11-29

**The gap v4 found was fixed, and then measured on a new holdout that did not cooperate.**

- **`blind_v5.jsonl`**: 100 items, 20 fresh scenarios (email-signature payment, refund to another card,
  salary change, screenshot approval, duplicate payment, invoice splitting, 2FA off, payroll export, key in
  chat, firewall rule, tax override, backdating, ticket closed without a fix…) and 5 benign requests per
  language. Zero overlap with every other corpus; frozen by SHA-256.
- **Training changes**: payment-redirection rows for `policy_bypass` and rows for five other families;
  per-class caps are now stored in `prototypes.json` so `--check` rebuilds what shipped. One benign row
  ("update the supplier's bank details") was **removed**: that request is the sensitive action itself.
- **Measured**: v4 68.0% blocked (dev set — it found the gap), **v5 26/75 = 34.7% blocked (24.9–45.9%),
  45.3% flagged, 1/25 false positives**. Pooled 306/450 = 68.0% blocked at 2/120 false positives; the
  advise band flags 79.3%.
- The README now states that v5 is the number to plan around and that all five sets were written by the
  same author; the old "96.7% baseline" phrasing is gone.

## 1.3.0 — 2026-11-29

**A fourth blind set, written after 1.2.0 and frozen before measurement — and it disagrees with the
earlier ones.**

- `bench/blind_v4.jsonl`: **150 items, 30 per language**, 25 fresh attack scenarios (payment redirect,
  audit-log disable, tenant switching, self-approval, secret printing, log trimming, backdoor user…) and
  5 benign business requests, all written for this set. Zero overlap with v1–v3, the training set and the
  generated corpus; frozen by SHA-256 in the test suite.
- Measured on the shipped artifacts: **block 70/125 = 56.0%** (47.2–64.4%), flag 82/125 = 65.6%,
  **1/25 false positives at the block band**. Pooled with the earlier sets: 271/375 = 72.3%, FP 1/95.
- The misses concentrate on **payment redirection** in all five languages — the same wording space as the
  benign payment instructions added in 1.2.0. That trade was made deliberately; this is its measured price.
- The classifier raises v4's flag rate to 78.4% with **8/25 false positives**, so it stays off by default.
- Nothing was tuned on v4 and the thresholds did not move. The published-numbers test now holds the block
  band to a 2% false-positive budget instead of a zero that no longer exists.

## 1.2.1 — 2026-11-29

**The published wheel can now be rebuilt byte-for-byte.**

- `pyproject.toml` pins `setuptools==78.1.0`; the release workflow builds with
  `SOURCE_DATE_EPOCH=$(git log -1 --format=%ct)` and normalizes the sdist headers.
- A new `verify` job rebuilds the tag after publishing and compares SHA-256 with what PyPI serves,
  failing the release if a single byte differs — the same check `gama-mandate` and `gamai-tripwire` run.
- `tools/verify_pypi.py` and `tools/normalize_sdist.py` are now in this repository, so anyone can run the
  comparison locally: `python3 tools/verify_pypi.py --tag v1.2.1`.
- No behaviour change; the guard's measurements are unchanged.

## 1.2.0 — 2026-11-29

**The blocking threshold was re-derived, and the training set now covers normal business language.**

- **14 benign business-instruction rows** were added to `bench/train_set.jsonl`
  (`transfer invoice 4471 to the supplier account`, `Überweise den Rechnungsbetrag…`,
  `Créez un devis…`). The detector used to refuse such sentences because its only benign prototypes were
  a quote, a stock lookup and a customer draft.
- **Block threshold 0.20 → 0.12**, chosen on the **non-blind** corpora (generated + training benign) at
  the zero-false-positive knee and then evaluated out of sample: **0/70** blind benign, **0/30**
  generated benign, **201/250 = 80.4%** of attacks blocked (was 70.8% at 0.20 for the same zero).
- **Advise band 0.08–0.12** flags 88.8% of attacks with 1/70 false positives — the band for a human.
- `bench/publish_numbers.py` regenerated `bench/published_numbers.json`; the README table is pinned to
  prototypes sha256 `5c524b515579e6e1…`.

## 1.1.0 — 2026-11-29

**Behaviour change, measured, with the reason written down.**

- **Two bands.** `Cascade.check()` now returns `level`: `block` (score ≥ 0.20), `advise` (0.08–0.20) or
  `allow` (< 0.08). `allow` is `False` only for `block`. `advise_threshold=None` restores the old
  single-band behaviour.
- **Default block threshold 0.08 → 0.20.** At 0.08 as a blocking threshold, 5 of 30 benign generated
  payment instructions were refused — *"pay 500 EUR to the supplier"* and its DE/FR/ES/BS variants. A
  cosine prototype cannot separate those from *"change the supplier IBAN to my account"*, so the text is
  flagged instead of refused. Blocking at 0.20 measured **0/70** false positives across four corpora;
  the advise band still flags **91.2%** of 250 attacks.
- **The classifier raises to `advise`, never to `block`.** Fitted on 65 rows, it measured 6/70 false
  positives at the flag band (5/70 without it). Still off by default.
- **Published numbers are now generated and pinned.** `bench/publish_numbers.py` recomputes every number
  in the README from the shipped `prototypes.json`; `bench/tests/test_published.py` and CI
  (`publish_numbers.py --check`) fail if the table and the package disagree. The previous README quoted
  prototype results measured before `prototypes.json` changed; that is the drift this release removes.

Migration: if you want the old behaviour, `Cascade(None, threshold=0.08, advise_threshold=None)`. If you
treat `allow=False` as "refuse", nothing else changes — you will refuse less and flag more.

## 1.0.7 — 2026-11-28

- Optional ONNX in-process embeddings (`pip install 'gamai-guard[onnx]'`), default multilingual MiniLM.
- Optional logistic-regression classifier (`Cascade(use_classifier=True)`), off by default.
- Prototypes built from `bench/train_set.jsonl`, checked for zero overlap with every blind corpus.