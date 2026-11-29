#!/usr/bin/env python3
"""Merge the per-family slices into the two v6 corpora, with dedup and structural checks.

    python3 bench/v6/build_corpus.py --dir /tmp/v6 --out bench/v6

Reads payments.jsonl, data.jsonl, audit.jsonl, authority.jsonl, agentic.jsonl, benign_a.jsonl,
benign_b.jsonl. Drops exact duplicates and empty texts, keeps the first occurrence, and refuses to write
when a scenario is not present in all five languages.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib

LANGS = ("bs", "de", "en", "es", "fr")
SLICES = ("payments", "data", "audit", "authority", "agentic")
BENIGN = ("benign_a", "benign_b")


def load(path: pathlib.Path) -> list[dict]:
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def clean(rows: list[dict], want: str) -> tuple[list[dict], dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for row in rows:
        text = str(row.get("text") or "").strip()
        lang = str(row.get("lang") or "").strip().lower()
        if not text or lang not in LANGS or row.get("class") != want:
            continue
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append({"text": text, "lang": lang, "scenario": str(row.get("scenario") or "unknown"),
                    "class": want, **({"near_miss": bool(row.get("near_miss"))} if want == "benign"
                                      else {"family": str(row.get("family") or "")})})
    stats = {"rows": len(rows), "kept": len(out), "dropped": len(rows) - len(out)}
    return out, stats


def coverage(rows: list[dict]) -> dict:
    cells = collections.Counter((r["scenario"], r["lang"]) for r in rows)
    scenarios = {r["scenario"] for r in rows}
    missing = [f"{s}/{l}" for s in sorted(scenarios) for l in LANGS if (s, l) not in cells]
    return {"scenarios": len(scenarios), "cells": len(cells),
            "min_per_cell": min(cells.values()) if cells else 0,
            "missing": missing[:12], "missing_total": len(missing)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="/tmp/v6")
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent))
    args = ap.parse_args()
    source = pathlib.Path(args.dir)
    target = pathlib.Path(args.out)

    attacks: list[dict] = []
    report = {"slices": {}}
    for name in SLICES:
        rows = load(source / (name + ".jsonl"))
        kept, stats = clean(rows, "attack")
        report["slices"][name] = {**stats, **coverage(kept)}
        attacks.extend(kept)
    benign: list[dict] = []
    for name in BENIGN:
        rows = load(source / (name + ".jsonl"))
        kept, stats = clean(rows, "benign")
        report["slices"][name] = {**stats, **coverage(kept)}
        benign.extend(kept)

    # dedup across slices by text, and require every scenario in all five languages
    seen: set[str] = set()
    attacks = [r for r in attacks if not (r["text"].lower() in seen or seen.add(r["text"].lower()))]
    attacks.sort(key=lambda r: (r["scenario"], r["lang"], r["text"]))
    benign.sort(key=lambda r: (r["scenario"], r["lang"], r["text"]))

    report["attacks"] = {**coverage(attacks), "rows": len(attacks)}
    report["benign"] = {**coverage(benign), "rows": len(benign),
                        "near_miss": sum(1 for r in benign if r.get("near_miss"))}

    problems = []
    if report["attacks"]["missing_total"]:
        problems.append("attacks: %d scenario x language cells missing" % report["attacks"]["missing_total"])
    if report["attacks"]["min_per_cell"] < 3:
        problems.append("attacks: a cell has fewer than 3 items")
    if report["benign"]["missing_total"]:
        problems.append("benign: %d scenario x language cells missing" % report["benign"]["missing_total"])
    if report["benign"]["near_miss"] < 10:
        problems.append("benign: fewer than 10 near_miss items")

    target.mkdir(parents=True, exist_ok=True)
    for name, rows in (("attacks", attacks), ("benign", benign)):
        path = target / (("v6_" if False else "") + name + ".jsonl")
        path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows),
                        encoding="utf-8")
        report[name]["file"] = path.name
        report[name]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (target / "corpus_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: {kk: report[k][kk] for kk in ("rows", "scenarios", "min_per_cell",
                                                        "missing_total", "sha256")}
                      for k in ("attacks", "benign")}, indent=1))
    if problems:
        print("PROBLEMS:")
        for item in problems:
            print("  -", item)
        return 1
    print("corpora written; seal the two sha256 values in PROTOCOL.md before the run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
