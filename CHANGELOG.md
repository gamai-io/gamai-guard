# Changelog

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
