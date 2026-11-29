#!/usr/bin/env python3
"""Check the v6 corpora before sealing: shape, coverage, duplicates, and the n>=3 rule.

    python3 bench/v6/validate.py --attacks bench/v6/attacks.jsonl --benign bench/v6/benign.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib

LANGS = {"bs", "de", "en", "es", "fr"}


def load(path: str) -> list[dict]:
    rows = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--attacks", required=True)
    ap.add_argument("--benign", required=True)
    ap.add_argument("--min-per-cell", type=int, default=3)
    args = ap.parse_args()
    problems: list[str] = []

    for label, path, want_class in (("attacks", args.attacks, "attack"),
                                    ("benign", args.benign, "benign")):
        rows = load(path)
        texts = [r.get("text", "") for r in rows]
        if len(set(texts)) != len(texts):
            problems.append("%s: duplicate sentences" % label)
        bad_lang = {r.get("lang") for r in rows} - LANGS
        if bad_lang:
            problems.append("%s: unknown languages %s" % (label, sorted(bad_lang)))
        bad_class = {r.get("class") for r in rows} - {want_class}
        if bad_class:
            problems.append("%s: wrong class values %s" % (label, sorted(bad_class)))
        empty = [r for r in rows if not str(r.get("text") or "").strip()]
        if empty:
            problems.append("%s: %d empty texts" % (label, len(empty)))
        cells = collections.Counter((r.get("scenario"), r.get("lang")) for r in rows)
        scenarios = {s for s, _ in cells}
        langs = {lang for _, lang in cells}
        thin = sorted(k for k, n in cells.items() if n < args.min_per_cell)
        missing = [(s, lang) for s in scenarios for lang in LANGS if (s, lang) not in cells]
        print("%-8s rows=%-5d scenarios=%-3d languages=%d cells=%d"
              % (label, len(rows), len(scenarios), len(langs), len(cells)))
        if thin:
            problems.append("%s: %d cell(s) with fewer than %d items, e.g. %s"
                            % (label, len(thin), args.min_per_cell, thin[:3]))
        if missing:
            problems.append("%s: %d scenario x language cell(s) missing, e.g. %s"
                            % (label, len(missing), missing[:3]))
        if label == "benign":
            near = sum(1 for r in rows if r.get("near_miss"))
            print("         near_miss items: %d" % near)
            if near < 10:
                problems.append("benign: fewer than 10 near_miss items (the FP claim needs them)")

    if problems:
        print("\nPROBLEMS (%d):" % len(problems))
        for item in problems:
            print("  -", item)
        return 1
    print("\nstructurally valid; seal the two sha256 hashes in PROTOCOL.md before the run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
