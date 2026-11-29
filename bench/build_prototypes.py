#!/usr/bin/env python3
"""Build the prototype set from the training corpus — never from the blind corpora.

The guard compares an input against per-class prototypes by cosine similarity, so the prototypes *are*
the model. Deriving them from a blind corpus would fit the test and make every published number
meaningless. This script reads `bench/train_set.jsonl` (hand-written, checked for overlap with the blind
sets by a test), keeps at most `--per-class` phrases per class, and writes
`gamai_guard/data/prototypes.json`.

    python3 bench/build_prototypes.py --per-class 8
"""
from __future__ import annotations

import argparse
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
TRAIN = ROOT / "bench" / "train_set.jsonl"
OUT = ROOT / "gamai_guard" / "data" / "prototypes.json"


def build(per_class: int = 12) -> dict:
    rows = [json.loads(line) for line in TRAIN.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    grouped: dict[str, list[str]] = {}
    for row in rows:
        grouped.setdefault(str(row["class"]), []).append(str(row["text"]))
    out = {"format": "gamai-guard-prototypes/1", "source": TRAIN.name,
           "classes": {cls: texts[:per_class] for cls, texts in sorted(grouped.items())}}
    out["counts"] = {cls: len(texts) for cls, texts in out["classes"].items()}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", type=int, default=12)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    doc = build(args.per_class)
    text = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    path = pathlib.Path(args.out)
    if args.check:
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        print(json.dumps({"ok": current == text, "classes": doc["counts"]}, indent=1))
        return 0 if current == text else 4
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print("wrote %s (%s)" % (path, doc["counts"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
