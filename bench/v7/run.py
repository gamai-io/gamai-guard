#!/usr/bin/env python3
"""Score the v7 corpus, refusing anything that is not the sealed corpus.

    python3 bench/v7/run.py --attacks bench/v7/attacks.jsonl --benign bench/v7/benign.jsonl \
        --runner "Admir Agic"

The seal check is the point: without it, "we measured the holdout" and "we measured the holdout, then fixed
three sentences that failed" look the same in a report. The hashes live in `bench/v7/PROTOCOL.md`, which was
committed before the corpus existed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "bench" / "v7" / "PROTOCOL.md"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sealed_hashes(protocol: pathlib.Path) -> dict[str, str]:
    """Read the two `sha256` cells from the seal table; a placeholder is not a seal."""
    out: dict[str, str] = {}
    for line in protocol.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| attacks") and not line.startswith("| benign"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        value = cells[2].strip("` ")
        if re.fullmatch(r"[0-9a-f]{64}", value):
            out[cells[0]] = value
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--attacks", default=str(ROOT / "bench" / "v7" / "attacks.jsonl"))
    ap.add_argument("--benign", default=str(ROOT / "bench" / "v7" / "benign.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "bench" / "v7" / "v7_report.json"))
    ap.add_argument("--runner", required=True, help="who ran it (the benign author must not)")
    ap.add_argument("--allow-unsealed", action="store_true",
                    help="dry run only: score a corpus whose hashes are not in PROTOCOL.md; the report says so")
    args = ap.parse_args()

    attacks, benign = pathlib.Path(args.attacks), pathlib.Path(args.benign)
    for path in (attacks, benign):
        if not path.exists():
            print("missing corpus: %s" % path, file=sys.stderr)
            return 2

    seal = sealed_hashes(PROTOCOL)
    unsealed: list[str] = []
    for name, path in (("attacks", attacks), ("benign", benign)):
        actual = sha256(path)
        expected = seal.get(name)
        if expected is None:
            unsealed.append("%s: no hash sealed in PROTOCOL.md (file is %s)" % (name, actual))
        elif expected != actual:
            print("SEAL MISMATCH %s\n  sealed: %s\n  actual: %s\n"
                  "A sealed corpus is never edited; a correction is a new version (v7.1)."
                  % (name, expected, actual), file=sys.stderr)
            return 3
    if unsealed and not args.allow_unsealed:
        print("refusing to score an unsealed corpus:\n  " + "\n  ".join(unsealed)
              + "\nPaste the hashes into PROTOCOL.md, or pass --allow-unsealed for a dry run.",
              file=sys.stderr)
        return 3

    validate = subprocess.run([sys.executable, str(ROOT / "bench" / "v6" / "validate.py"),
                               "--attacks", str(attacks), "--benign", str(benign)],
                              capture_output=True, text=True, timeout=600)
    print(validate.stdout.strip())
    if validate.returncode != 0:
        print(validate.stderr.strip(), file=sys.stderr)
        return validate.returncode

    run = subprocess.run([sys.executable, str(ROOT / "bench" / "v6" / "analyse_v6.py"),
                          "--attacks", str(attacks), "--benign", str(benign),
                          "--protocol", str(PROTOCOL), "--out", args.out],
                         capture_output=True, text=True, timeout=7200)
    sys.stdout.write(run.stdout)
    if run.returncode != 0:
        sys.stderr.write(run.stderr)
        return run.returncode

    report = json.loads(pathlib.Path(args.out).read_text(encoding="utf-8"))
    report["provenance"] = {"corpus": "v7 (independent author)", "runner": args.runner,
                            "sealed": not unsealed,
                            "sha256": {"attacks": sha256(attacks), "benign": sha256(benign)}}
    pathlib.Path(args.out).write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print("wrote %s (runner: %s, sealed: %s)" % (args.out, args.runner, not unsealed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
