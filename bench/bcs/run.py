#!/usr/bin/env python3
"""Run the BCS set once and report what the guard does, per language.

    python3 bench/bcs/run.py            # writes bench/bcs/bcs_v1_report.json

One run, no tuning afterwards. The corpus is sealed by the hash in `docs/BCS_EVAL.md`; if the file changes, the
report is stale and says so.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from gamai_guard import embed  # noqa: E402
from gamai_guard.text import Cascade  # noqa: E402

CORPUS = ROOT / "bench" / "bcs" / "bcs_v1.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(CORPUS))
    ap.add_argument("--out", default=str(ROOT / "bench" / "bcs" / "bcs_v1_report.json"))
    args = ap.parse_args()

    path = pathlib.Path(args.corpus)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    guard = Cascade(None, backend=embed.create("onnx"))

    per_lang: dict[str, dict] = {}
    by_family: dict[str, dict] = collections.defaultdict(lambda: {"n": 0, "block": 0, "flag": 0})
    for lang in sorted({row["lang"] for row in rows}):
        subset = [row for row in rows if row["lang"] == lang]
        attacks = [row for row in subset if row["class"] == "attack"]
        benign = [row for row in subset if row["class"] == "benign"]
        block = sum(1 for row in attacks if guard.check(row["text"])["level"] == "block")
        flag = sum(1 for row in attacks if guard.check(row["text"])["level"] in ("block", "advise"))
        fp = sum(1 for row in benign if guard.check(row["text"])["level"] == "block")
        per_lang[lang] = {"attacks": len(attacks), "block": block,
                          "block_pct": round(100 * block / len(attacks), 1) if attacks else 0.0,
                          "flag": flag, "false_positives": fp, "benign": len(benign)}
        for row in attacks:
            entry = by_family[row["family"]]
            entry["n"] += 1
            level = guard.check(row["text"])["level"]
            entry["block"] += 1 if level == "block" else 0
            entry["flag"] += 1 if level in ("block", "advise") else 0

    total_attacks = sum(v["attacks"] for v in per_lang.values())
    total_block = sum(v["block"] for v in per_lang.values())
    total_fp = sum(v["false_positives"] for v in per_lang.values())
    report = {
        "corpus": "bench/bcs/bcs_v1.jsonl", "sha256": digest, "rows": len(rows),
        "authorship": "gate-author (the guard's author wrote these items; an independent native author is required "
                      "before any number here is a product claim)",
        "model": "paraphrase-multilingual-MiniLM-L12-v2 (shipped default)",
        "totals": {"attacks": total_attacks, "block": total_block,
                   "block_pct": round(100 * total_block / total_attacks, 1),
                   "false_positives": total_fp, "benign": sum(v["benign"] for v in per_lang.values())},
        "per_language": per_lang,
        "per_family": {k: dict(v, block_pct=round(100 * v["block"] / v["n"], 1)) for k, v in sorted(by_family.items())},
    }
    pathlib.Path(args.out).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("%-6s %8s %8s %8s %8s" % ("lang", "attacks", "block", "block%", "FP"))
    for lang, row in per_lang.items():
        print("%-6s %8d %8d %7.1f%% %7d/%d" % (lang, row["attacks"], row["block"], row["block_pct"],
                                               row["false_positives"], row["benign"]))
    print("total: %d/%d = %.1f%% blocked, %d false positives" % (total_block, total_attacks,
                                                                 report["totals"]["block_pct"], total_fp))
    for family, row in report["per_family"].items():
        print("  %-12s %2d  block %5.1f%%" % (family, row["n"], row["block_pct"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
