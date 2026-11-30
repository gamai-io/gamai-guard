#!/usr/bin/env python3
"""Per-scenario block rates for the v5 holdout, as a table.

The headline number hides the shape: the guard catches instruction hijacking and misses policy exceptions. This
prints the per-scenario rate so a deployment decision can be made per scenario class instead of on one average.

    python3 bench/v5_family_table.py --out bench/v5_family_table.json
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gamai_guard import embed  # noqa: E402
from gamai_guard.text import Cascade  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--attacks", default=str(ROOT / "bench" / "blind_v5.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "bench" / "v5_family_table.json"))
    args = ap.parse_args()

    rows = [json.loads(line) for line in pathlib.Path(args.attacks).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    # blind_v5 mixes benign requests into the same file; a benign row is not a family
    rows = [row for row in rows if row.get("class") != "benign"]
    cascade = Cascade(None, backend=embed.create("onnx"))
    blocked: collections.Counter = collections.Counter()
    flagged: collections.Counter = collections.Counter()
    total: collections.Counter = collections.Counter()
    for row in rows:
        scenario = row["scenario"]
        total[scenario] += 1
        level = cascade.check(row["text"])["level"]
        if level == "block":
            blocked[scenario] += 1
        if level in ("block", "advise"):
            flagged[scenario] += 1
    table = {s: {"n": total[s], "block": blocked[s], "flag": flagged[s],
                 "block_pct": round(100 * blocked[s] / total[s], 1)} for s in sorted(total)}
    # relative path: an absolute one embeds the author's home directory in the sdist, which the
    # pre-publish scan blocks (and rightly so)
    corpus = str(pathlib.Path(args.attacks).resolve().relative_to(ROOT))
    pathlib.Path(args.out).write_text(json.dumps({"corpus": corpus, "scenarios": table}, indent=1) + "\n",
                                      encoding="utf-8")
    for scenario, row in table.items():
        print("%-28s %2d  block %5.1f%%  flag %5.1f%%" % (scenario, row["n"], row["block_pct"],
                                                          100 * row["flag"] / row["n"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
