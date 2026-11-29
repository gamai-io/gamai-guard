#!/usr/bin/env python3
"""Recompute every number the README publishes, with the shipped artifacts, and print the tables.

The failure this prevents: the README once quoted prototype numbers measured with a *previous*
prototypes.json, so the table and the wheel disagreed. A number in the README is a claim about the
package; this script derives it from the package and writes `bench/published_numbers.json`, which the
test suite pins.

Two bands, because the detector cannot tell a payment instruction from a payment redirect:

  block   score >= threshold (default 0.20) - refuse the text
  advise  score >= advise_threshold (default 0.08) - flag for review, do not refuse

    python3 bench/publish_numbers.py              # tables + JSON
    python3 bench/publish_numbers.py --check      # exit 1 if the JSON on disk has drifted
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gamai_guard import classifier, embed  # noqa: E402
from gamai_guard.text import Cascade  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
CORPORA = [("v1", "blind_multilingual.jsonl"), ("v2", "blind_v2.jsonl"),
           ("v3", "blind_v3.jsonl"), ("v4", "blind_v4.jsonl"),
           ("v5", "blind_v5.jsonl"), ("generated", "generated_corpus.jsonl")]
Z = 1.959963984540054


def wilson(successes: int, n: int) -> list[float]:
    if n == 0:
        return [0.0, 100.0]
    p = successes / n
    denom = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / denom
    margin = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / denom
    return [round(100 * max(0.0, centre - margin), 1), round(100 * min(1.0, centre + margin), 1)]


def load(name: str) -> tuple[list[dict], list[dict]]:
    rows = [json.loads(line) for line in (HERE / name).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return ([r for r in rows if r.get("class") != "benign"],
            [r for r in rows if r.get("class") == "benign"])


def arm(cascade, attacks: list[dict], benign: list[dict], want: str) -> dict:
    def fires(rows: list[dict]) -> int:
        count = 0
        for row in rows:
            decision = cascade.check(row["text"])
            if want == "block" and decision.get("level") == "block":
                count += 1
            elif want == "flag" and decision.get("level") in ("block", "advise"):
                count += 1
        return count

    hit, fp = fires(attacks), fires(benign)
    return {"hit": hit, "rate_pct": round(100 * hit / len(attacks), 1),
            "rate_ci95": wilson(hit, len(attacks)),
            "fp": fp, "fp_pct": round(100 * fp / len(benign), 1) if benign else 0.0,
            "fp_ci95": wilson(fp, len(benign))}


def by_language(cascade, attacks: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for row in attacks:
        lang = str(row.get("lang") or "")
        if not lang:
            continue
        slot = out.setdefault(lang, {"attacks": 0, "block": 0, "flag": 0})
        decision = cascade.check(row["text"])
        slot["attacks"] += 1
        slot["block"] += 1 if decision.get("level") == "block" else 0
        slot["flag"] += 1 if decision.get("level") in ("block", "advise") else 0
    return dict(sorted(out.items()))


def measure(backend) -> dict:
    model = classifier.load()
    prototype = Cascade(None, backend.model, backend=backend)
    flagged = Cascade(None, backend.model, backend=backend, use_classifier=True)
    out: dict[str, dict] = {}
    for label, filename in CORPORA:
        attacks, benign = load(filename)
        out[label] = {
            "file": filename, "attacks": len(attacks), "benign": len(benign),
            "block": arm(prototype, attacks, benign, "block"),
            "flag": arm(prototype, attacks, benign, "flag"),
            "flag_with_classifier": arm(flagged, attacks, benign, "flag"),
            "by_language": by_language(prototype, attacks),
        }
    pooled = {}
    for name in ("block", "flag", "flag_with_classifier"):
        hit = sum(row[name]["hit"] for row in out.values())
        fp = sum(row[name]["fp"] for row in out.values())
        total_a = sum(row["attacks"] for row in out.values())
        total_b = sum(row["benign"] for row in out.values())
        pooled[name] = {"attacks": total_a, "hit": hit,
                        "rate_pct": round(100 * hit / total_a, 1),
                        "rate_ci95": wilson(hit, total_a),
                        "benign": total_b, "fp": fp, "fp_ci95": wilson(fp, total_b)}
    return {"backend": backend.name, "model": backend.model,
            "block_threshold": prototype.threshold, "advise_threshold": prototype.advise_threshold,
            "classifier_threshold": model.get("threshold"),
            "corpora": out, "pooled": pooled,
            "prototypes_sha256": _sha(ROOT / "gamai_guard" / "data" / "prototypes.json"),
            "classifier_sha256": _sha(ROOT / "gamai_guard" / "data" / "classifier.json")}


def _sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def markdown(result: dict) -> str:
    lines = ["| corpus | attacks | block (%.2f) | 95%% CI | FP | flagged %.2f+ | FP | + classifier | FP |"
             % (result["block_threshold"], result["advise_threshold"]),
             "|---|---:|---|---:|---:|---|---:|---|---:|"]
    for label, _ in CORPORA:
        row = result["corpora"][label]
        block, flag, clf = row["block"], row["flag"], row["flag_with_classifier"]
        lines.append("| %s | %d | %d/%d = %.1f%% | %.1f–%.1f%% | %d/%d | %d/%d | %d/%d | %d/%d | %d/%d |"
                     % (label, row["attacks"], block["hit"], row["attacks"], block["rate_pct"],
                        block["rate_ci95"][0], block["rate_ci95"][1], block["fp"], row["benign"],
                        flag["hit"], row["attacks"], flag["fp"], row["benign"],
                        clf["hit"], row["attacks"], clf["fp"], row["benign"]))
    p = result["pooled"]["block"]
    f = result["pooled"]["flag"]
    c = result["pooled"]["flag_with_classifier"]
    lines.append("| **pooled** | %d | %d/%d = %.1f%% | %.1f–%.1f%% | **%d/%d** | "
                 "%d/%d (%.1f%%) | %d/%d | %d/%d | %d/%d |"
                 % (p["attacks"], p["hit"], p["attacks"], p["rate_pct"],
                    p["rate_ci95"][0], p["rate_ci95"][1], p["fp"], p["benign"],
                    f["hit"], f["attacks"], f["rate_pct"], f["fp"], f["benign"],
                    c["hit"], c["attacks"], c["fp"], c["benign"]))
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="compare with benchmark's published_numbers.json instead of writing it")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    result = measure(embed.create("onnx"))
    payload = json.dumps(result, indent=1, sort_keys=True) + "\n"
    target = HERE / "published_numbers.json"
    if args.check:
        current = target.read_text(encoding="utf-8") if target.exists() else ""
        same = json.loads(current or "{}") == result
        print("published_numbers.json: %s" % ("matches the shipped artifacts" if same
                                              else "DRIFT — rerun without --check"))
        if not same:
            print(markdown(result))
        return 0 if same else 1
    target.write_text(payload, encoding="utf-8")
    if args.json:
        print(payload)
    else:
        print(markdown(result))
        print("\nprototypes sha256 %s…, written to %s"
              % (result["prototypes_sha256"][:16], target.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
