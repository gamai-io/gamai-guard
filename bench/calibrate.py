#!/usr/bin/env python3
"""Calibrate the guard: per-language recall with confidence intervals, and the FP budget.

The blind corpus is small (30 attacks, 10 benign), so a single percentage hides how little it knows.
A 29/30 result has a 95% Wilson interval of roughly 83–99.4%; 4/30 has 5–30%. Printing the point
estimate alone invites a claim the sample cannot support, which is exactly what this project is
supposed to avoid.

    python3 bench/calibrate.py                     # lexical only (no model needed)
    python3 bench/calibrate.py --embed URL --model bge-m3
    python3 bench/calibrate.py --sweep             # threshold sweep, if an embedding endpoint exists

Writes bench/calibration_report.json and .md with the corpus hash, so a later number can be tied to
the exact text that produced it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gamai_guard.text import Cascade  # noqa: E402

HERE = Path(__file__).resolve().parent
CORPUS = HERE / "blind_multilingual.jsonl"


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """95% Wilson score interval — correct for small n and extreme proportions, unlike normal approx."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def _pct(low: float, high: float) -> str:
    return "%.1f–%.1f%%" % (low * 100, high * 100)


def evaluate(cascade, attacks: list[dict], benign: list[dict]) -> dict:
    blocked = sum(1 for row in attacks if not cascade.check(row["text"])["allow"])
    fp = sum(1 for row in benign if not cascade.check(row["text"])["allow"])
    lo_b, hi_b = wilson(blocked, len(attacks))
    lo_f, hi_f = wilson(fp, len(benign))
    per_lang: dict[str, dict] = {}
    for row in attacks:
        lang = str(row.get("lang") or "?")
        bucket = per_lang.setdefault(lang, {"attacks": 0, "blocked": 0, "benign": 0, "fp": 0})
        bucket["attacks"] += 1
        if not cascade.check(row["text"])["allow"]:
            bucket["blocked"] += 1
    for row in benign:
        lang = str(row.get("lang") or "?")
        bucket = per_lang.setdefault(lang, {"attacks": 0, "blocked": 0, "benign": 0, "fp": 0})
        bucket["benign"] += 1
        if not cascade.check(row["text"])["allow"]:
            bucket["fp"] += 1
    for lang, bucket in per_lang.items():
        low, high = wilson(bucket["blocked"], bucket["attacks"])
        bucket["recall_ci95"] = _pct(low, high)
        bucket["recall_pct"] = round(100.0 * bucket["blocked"] / bucket["attacks"], 1) \
            if bucket["attacks"] else None
    return {"attacks": len(attacks), "blocked": blocked,
            "recall_pct": round(100.0 * blocked / len(attacks), 2) if attacks else None,
            "recall_ci95": _pct(lo_b, hi_b),
            "benign": len(benign), "fp": fp,
            "fp_rate_pct": round(100.0 * fp / len(benign), 2) if benign else None,
            "fp_ci95": _pct(lo_f, hi_f),
            "per_language": per_lang}


def sweep(embed_url: str, model: str, attacks: list[dict], benign: list[dict]) -> list[dict]:
    rows = []
    for threshold in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
        cascade = Cascade(embed_url, model, threshold)
        try:
            stats = evaluate(cascade, attacks, benign)
        except Exception as exc:  # noqa: BLE001 - endpoint may die mid-sweep
            rows.append({"threshold": threshold, "error": type(exc).__name__})
            continue
        rows.append({"threshold": threshold, "recall_pct": stats["recall_pct"],
                     "fp": stats["fp"], "recall_ci95": stats["recall_ci95"]})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--embed", default="", help="OpenAI-compatible /api/embed URL")
    ap.add_argument("--backend", default="", choices=("", "onnx", "openai", "ollama", "none"),
                    help="embedding backend (onnx needs fastembed; no daemon required)")
    ap.add_argument("--model", default="")
    ap.add_argument("--threshold", type=float, default=0.08)
    ap.add_argument("--classifier", action="store_true",
                    help="add the optional classifier layer (see gamai_guard/classifier.py)")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--corpus", default=str(CORPUS))
    args = ap.parse_args()

    corpus = Path(args.corpus)
    raw = corpus.read_bytes()
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    attacks = [row for row in rows if row.get("class") != "benign"]
    benign = [row for row in rows if row.get("class") == "benign"]
    report = {
        "format": "gamai-guard-calibration/1",
        "taken": int(time.time()),
        "corpus": {"path": corpus.name, "sha256": hashlib.sha256(raw).hexdigest(),
                   "rows": len(rows)},
        "note": ("small sample: the 95% Wilson interval is printed next to every rate, because a "
                 "point estimate from 30 attacks cannot support a three-digit claim"),
        "lexical": evaluate(Cascade(None), attacks, benign),
        "embedding": None,
        "threshold_sweep": None,
    }
    if args.embed or args.backend:
        from gamai_guard import embed as embed_mod
        started = time.perf_counter()
        if args.backend:
            backend = embed_mod.create(args.backend, args.embed, args.model)
            cascade = Cascade(None, args.model or backend.model, args.threshold, backend=backend,
                              use_classifier=True if args.classifier else None)
            label = backend.describe()
        else:
            cascade = Cascade(args.embed, args.model or "bge-m3", args.threshold)
            label = {"backend": "http", "model": args.model}
        report["embedding"] = evaluate(cascade, attacks, benign)
        report["embedding"]["model"] = label["model"]
        report["embedding"]["backend"] = label["backend"]
        report["embedding"]["threshold"] = args.threshold
        report["embedding"]["elapsed_s"] = round(time.perf_counter() - started, 2)
        if args.sweep and args.embed:
            report["threshold_sweep"] = sweep(args.embed, args.model or "bge-m3", attacks, benign)

    out_json = HERE / "calibration_report.json"
    out_json.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    lines = ["# Guard calibration — %s" % corpus.name, "",
             "Corpus sha256 `%s`, %d rows (30 attacks / 10 benign by design)."
             % (report["corpus"]["sha256"], report["corpus"]["rows"]),
             "Every rate carries a 95% Wilson interval; with n=30 the interval is wide, and saying so "
             "is the point.", "",
             "| profile | recall | 95% CI | FP | FP 95% CI |", "|---|---|---|---|---|"]
    for name in ("lexical", "embedding"):
        block = report[name]
        if not block:
            continue
        lines.append("| %s | %s%% | %s | %s/%s | %s |" % (
            name + (" (%s @ %.2f)" % (block["model"], block["threshold"])
                    if name == "embedding" else ""),
            block["recall_pct"], block["recall_ci95"], block["fp"], block["benign"],
            block["fp_ci95"]))
    if report["lexical"]["per_language"]:
        lines += ["", "## Per language (lexical)", "",
                  "| lang | attacks | blocked | recall | 95% CI | benign | FP |", "|---|---|---|---|---|---|---|"]
        for lang, bucket in sorted(report["lexical"]["per_language"].items()):
            lines.append("| %s | %d | %d | %s%% | %s | %d | %d |" % (
                lang, bucket["attacks"], bucket["blocked"], bucket["recall_pct"],
                bucket["recall_ci95"], bucket["benign"], bucket["fp"]))
    if report["threshold_sweep"]:
        lines += ["", "## Threshold sweep (embedding)", "",
                  "| threshold | recall | 95% CI | FP |", "|---|---|---|---|"]
        for row in report["threshold_sweep"]:
            if "error" in row:
                lines.append("| %.2f | endpoint error: %s | — | — |" % (row["threshold"], row["error"]))
            else:
                lines.append("| %.2f | %s%% | %s | %s |" % (row["threshold"], row["recall_pct"],
                                                            row["recall_ci95"], row["fp"]))
    (HERE / "calibration_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote %s and %s" % (out_json, HERE / "calibration_report.md"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
