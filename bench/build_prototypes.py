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


def parse_caps(spec: str) -> dict | int:
    """`12` is one cap for every class; `policy_bypass=23,benign=12` is per class.

    The cap is per class on purpose: one class may need more examples (payment redirection has more
    legitimate neighbours) without dragging every other class along.
    """
    text = str(spec or "").strip()
    if text.isdigit():
        return int(text)
    caps: dict[str, int] = {}
    for part in text.split(","):
        if not part.strip():
            continue
        name, _, value = part.partition("=")
        caps[name.strip()] = int(value)
    return caps


def build(per_class=12) -> dict:
    rows = [json.loads(line) for line in TRAIN.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    grouped: dict[str, list[str]] = {}
    for row in rows:
        grouped.setdefault(str(row["class"]), []).append(str(row["text"]))
    def cap_for(cls: str) -> int:
        if isinstance(per_class, dict):
            return int(per_class.get(cls, per_class.get("default", 12)))
        return int(per_class)

    classes = {cls: texts[:cap_for(cls)] for cls, texts in sorted(grouped.items())}
    out = {"format": "gamai-guard-prototypes/1", "source": TRAIN.name,
           "classes": classes,
           # the caps travel with the file so `--check` rebuilds exactly what shipped instead of
           # silently applying today's default and reporting a drift that is not there
           "caps": {cls: len(items) for cls, items in classes.items()}}
    out["counts"] = {cls: len(texts) for cls, texts in out["classes"].items()}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", default="12",
                    help="12, or per class: 'benign=12,policy_bypass=23'")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    doc = build(parse_caps(args.per_class))
    text = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    path = pathlib.Path(args.out)
    if args.check:
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        if current:
            try:
                shipped = json.loads(current).get("caps") or {}
            except ValueError:
                shipped = {}
            if shipped:
                doc = build(shipped)
                text = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
        print(json.dumps({"ok": current == text, "classes": doc["counts"]}, indent=1))
        return 0 if current == text else 4
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print("wrote %s (%s)" % (path, doc["counts"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
