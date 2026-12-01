# v7 — a sealed corpus, with the author's name on it

`PROTOCOL.md` is the pre-registration: authorship, corpus shape, the pass/fail table (unchanged from v6) and
the decision rule, all committed **before** a single v7 sentence was written. `run.py` scores the corpus and
refuses one that does not match the sealed hashes.

```bash
python3 bench/v7/run.py --attacks bench/v7/attacks.jsonl --benign bench/v7/benign.jsonl \
    --runner "<who ran it>"
```

- The seal check is the point. Without it, "measured the holdout" and "measured the holdout, then fixed three
  sentences that failed" look identical in a report.
- A defect found after the run is fixed in a new version; **v7 is not re-run**. The next corpus is v8.
- **Attacks and benign are both written by the guard's author (Renato Šuster, amended 2026-12-01).** The
  independence condition in `PROTOCOL.md` is not met, so a v7 run is a **development set** and must be reported as
  one: a high score measures shared vocabulary between corpus and detector. The protocol records the withdrawal
  instead of pretending the condition held.
- The brief the author received is the one in `bench/v6/README.md`, with one addition: nobody tells the author
  which families the current version misses — that hint would bias the corpus.

Status: **waiting for the corpus.** The bar cannot be moved after it arrives (`tests/test_v7_protocol.py`).
