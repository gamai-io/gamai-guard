#!/usr/bin/env python3
"""The interval that matches how the corpus was built: scenarios are the clusters, not items.

v5 is 15 attack scenarios translated into five languages. A Wilson interval over 75 items treats the five
translations as independent evidence; they are not. This resamples scenarios and reports the design effect.

    python3 bench/cluster_ci.py --corpus bench/blind_v5.jsonl --cluster scenario
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gamai_guard import embed  # noqa: E402
from gamai_guard.text import Cascade  # noqa: E402

Z = 1.959963984540054


def wilson(k: int, n: int) -> tuple[float, float]:
    if not n:
        return 0.0, 1.0
    p = k / n
    denom = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / denom
    margin = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / denom
    return max(0.0, centre - margin), min(1.0, centre + margin)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(ROOT / "bench" / "blind_v5.jsonl"))
    ap.add_argument("--cluster", default="scenario")
    ap.add_argument("--iterations", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=20261129)
    args = ap.parse_args()

    rows = [json.loads(line) for line in open(args.corpus, encoding="utf-8") if line.strip()]
    attacks = [r for r in rows if r.get("class") != "benign"]
    cascade = Cascade(None, backend=embed.create("onnx"))
    clusters: dict[str, list[bool]] = {}
    for row in attacks:
        hit = cascade.check(row["text"])["level"] == "block"
        clusters.setdefault(str(row.get(args.cluster) or "?"), []).append(hit)

    total = sum(len(v) for v in clusters.values())
    blocked = sum(sum(1 for hit in v if hit) for v in clusters.values())
    rng = random.Random(args.seed)
    keys = sorted(clusters)
    rates = []
    for _ in range(args.iterations):
        drawn = [rng.choice(keys) for _ in keys]
        hits = sum(sum(1 for hit in clusters[k] if hit) for k in drawn)
        n = sum(len(clusters[k]) for k in drawn)
        if n:
            rates.append(hits / n)
    rates.sort()
    low = rates[int(0.025 * len(rates))]
    high = rates[int(0.975 * len(rates)) - 1]
    naive = wilson(blocked, total)
    p = blocked / total
    boot_var = ((high - low) / (2 * Z)) ** 2
    deff = boot_var / (p * (1 - p) / total) if 0 < p < 1 else float("nan")
    out = {"corpus": pathlib.Path(args.corpus).name, "cluster": args.cluster,
           "clusters": len(clusters), "items": total, "blocked": blocked,
           "rate_pct": round(100 * p, 1),
           "item_ci_pct": [round(100 * naive[0], 1), round(100 * naive[1], 1)],
           "cluster_ci_pct": [round(100 * low, 1), round(100 * high, 1)],
           "design_effect": round(deff, 2),
           "effective_n": round(total / deff, 1) if deff else None}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
