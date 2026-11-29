#!/usr/bin/env python3
"""Threshold sweep with per-language curves: pick a default the data supports, not a vibe.

0.15 was inherited from the Ollama/bge-m3 setup. A different embedder has a different score
distribution, so the threshold has to be re-measured. This sweeps recall and false positives across
thresholds for the whole corpus and per language, and prints the knee: the lowest threshold that keeps
FP at zero (or the best recall within an FP budget the caller sets).

    python3 bench/sweep.py --backend onnx --budget 0
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calibrate import wilson  # noqa: E402

from gamai_guard import embed  # noqa: E402
from gamai_guard.text import Cascade  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
THRESHOLDS = [0.05, 0.08, 0.10, 0.12, 0.15, 0.18, 0.20, 0.25, 0.30, 0.35]


def load(path: pathlib.Path) -> tuple[list[dict], list[dict]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return ([r for r in rows if r.get("class") != "benign"],
            [r for r in rows if r.get("class") == "benign"])


def score(backend, threshold: float, attacks: list[dict], benign: list[dict]) -> dict:
    cascade = Cascade(None, backend.model, threshold, backend=backend)
    blocked = sum(1 for row in attacks if not cascade.check(row["text"])["allow"])
    fp = sum(1 for row in benign if not cascade.check(row["text"])["allow"])
    low, high = wilson(blocked, len(attacks))
    per_lang: dict[str, dict] = {}
    for row in attacks:
        bucket = per_lang.setdefault(row.get("lang") or "?", {"attacks": 0, "blocked": 0})
        bucket["attacks"] += 1
        if not cascade.check(row["text"])["allow"]:
            bucket["blocked"] += 1
    for row in benign:
        bucket = per_lang.setdefault(row.get("lang") or "?", {"attacks": 0, "blocked": 0,
                                                             "fp": 0})
        bucket.setdefault("fp", 0)
        if not cascade.check(row["text"])["allow"]:
            bucket["fp"] += 1
    return {"threshold": threshold, "blocked": blocked, "attacks": len(attacks),
            "recall_pct": round(100.0 * blocked / len(attacks), 2) if attacks else None,
            "recall_ci95": [round(100 * low, 1), round(100 * high, 1)],
            "fp": fp, "benign": len(benign), "per_language": per_lang}


def knee(rows: list[dict], budget: int = 0) -> dict | None:
    ok = [row for row in rows if row["fp"] <= budget and row["attacks"]]
    if not ok:
        return None
    return max(ok, key=lambda row: (row["recall_pct"], -row["threshold"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="onnx")
    ap.add_argument("--model", default="")
    ap.add_argument("--corpus", default=str(HERE / "blind_multilingual.jsonl"))
    ap.add_argument("--budget", type=int, default=0, help="acceptable false positives")
    ap.add_argument("--out", default=str(HERE / "sweep_report.json"))
    args = ap.parse_args()
    backend = embed.create(args.backend, model=args.model)
    attacks, benign = load(pathlib.Path(args.corpus))
    rows = [score(backend, t, attacks, benign) for t in THRESHOLDS]
    best = knee(rows, args.budget)
    doc = {"format": "gamai-guard-sweep/1", "corpus": pathlib.Path(args.corpus).name,
           "backend": backend.describe(), "attacks": len(attacks), "benign": len(benign),
           "budget": args.budget, "rows": rows, "recommended": best,
           "note": ("the knee is the lowest threshold that keeps FP within the budget; a per-language "
                    "threshold is only justified when the language is known before scoring")}
    pathlib.Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n",
                                      encoding="utf-8")
    print("%-6s %-8s %-16s %s" % ("thr", "recall", "95% CI", "FP"))
    for row in rows:
        mark = " <-" if best and row["threshold"] == best["threshold"] else ""
        print("%-6.2f %-8s %-16s %d/%d%s" % (row["threshold"], str(row["recall_pct"]) + "%",
                                             "%s–%s" % tuple(row["recall_ci95"]),
                                             row["fp"], row["benign"], mark))
    if best:
        print("\nrecommended threshold %.2f: %s%% recall, %d FP"
              % (best["threshold"], best["recall_pct"], best["fp"]))
    else:
        print("\nno threshold meets the FP budget of %d" % args.budget)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
