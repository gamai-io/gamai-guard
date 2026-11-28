"""Optional classifier layer: a second opinion that costs false positives, and says so.

The prototype-cosine detector holds 0 false positives across 70 benign items but only reaches ~80% on
paraphrased attacks (v3). A logistic regression trained on the 65-row training set lifts that to 84–91%
— at the price of 1–2 false positives, and 2/10 on the smallest benign set. Numbers, from
`bench/train_classifier.py` at threshold 0.9:

    corpus            prototype (0.08)      classifier (0.9)
    v1                100% / 0% FP          100% / 20% FP
    v2                 90% / 0%             100% / 0%
    v3                 80% / 0%              84% / 0%
    generated          92.5% / 0%           91% / 3.3%

So it is **off by default**. Enable it with `Cascade(use_classifier=True)` or
`GAMAI_GUARD_CLASSIFIER=1` when recall matters more than a review queue, and keep the trade-off in view:
a classifier trained on 65 rows is a direction, not a guarantee.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

DATA = Path(__file__).with_name("data") / "classifier.json"


class ClassifierError(RuntimeError):
    pass


def load(path: Path | None = None) -> dict:
    path = path or DATA
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ClassifierError("no classifier at %s (run bench/train_classifier.py --write)" % path) from exc
    if not doc.get("w") or not doc.get("dim"):
        raise ClassifierError("classifier file is incomplete")
    return doc


def probability(model: dict, vector: list[float]) -> float:
    if len(vector) != int(model["dim"]):
        raise ClassifierError("vector dim %d != model dim %d" % (len(vector), int(model["dim"])))
    z = float(model.get("b") or 0.0) + sum(w * x for w, x in zip(model["w"], vector))
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def enabled() -> bool:
    return os.getenv("GAMAI_GUARD_CLASSIFIER", "0").strip().lower() in ("1", "true", "yes")


def verdict(model: dict, vector: list[float], threshold: float | None = None) -> dict:
    limit = float(threshold if threshold is not None else (model.get("threshold") or 0.9))
    score = probability(model, vector)
    return {"score": round(score, 4), "threshold": limit, "block": score >= limit,
            "cv_accuracy_pct": model.get("cv_accuracy_pct")}
