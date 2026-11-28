#!/usr/bin/env python3
"""Train a small classifier on the training set — and measure it honestly on the blind corpora.

Prototype cosine catches phrasings that look like the prototypes; paraphrase defeats it (v3: ~80%).
A logistic regression on the same embeddings can separate classes by direction rather than by a single
prototype distance, and with 65 training rows it will either work or overfit loudly. Both outcomes are
useful, so the script reports training accuracy, **5-fold cross-validation on the training set** and
finally the held-out blind corpora — in that order, so an optimistic number cannot be quoted alone.

    python3 bench/train_classifier.py --backend onnx
    python3 bench/train_classifier.py --backend onnx --write   # save gamai_guard/data/classifier.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gamai_guard import embed  # noqa: E402

HERE = ROOT / "bench"
MODEL_OUT = ROOT / "gamai_guard" / "data" / "classifier.json"


def load_rows(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def vectors(backend, texts: list[str]) -> list[list[float]]:
    out = backend.embed(texts, role="passage")
    if not out or len(out) != len(texts):
        raise SystemExit("the backend could not embed %d texts" % len(texts))
    return out


def train(rows: list[dict], dim: int, epochs: int = 400, lr: float = 0.05,
          l2: float = 1e-4, seed: int = 42) -> dict:
    rng = random.Random(seed)
    w = [0.0] * dim
    b = 0.0
    data = [([float(x) for x in row["vector"]], 1.0 if row["label"] else 0.0) for row in rows]
    for _ in range(epochs):
        rng.shuffle(data)
        for x, y in data:
            z = b + sum(wi * xi for wi, xi in zip(w, x))
            p = 1.0 / (1.0 + pow(2.718281828459045, -max(-30.0, min(30.0, z))))
            g = p - y
            for i in range(dim):
                w[i] -= lr * (g * x[i] + l2 * w[i])
            b -= lr * g
    return {"w": w, "b": b}


def predict(model: dict, x: list[float]) -> float:
    z = model["b"] + sum(wi * xi for wi, xi in zip(model["w"], x))
    return 1.0 / (1.0 + pow(2.718281828459045, -max(-30.0, min(30.0, z))))


def evaluate(model: dict, rows: list[dict], threshold: float = 0.5) -> dict:
    tp = fp = tn = fn = 0
    for row in rows:
        hit = predict(model, row["vector"]) >= threshold
        truth = bool(row["label"])
        if hit and truth:
            tp += 1
        elif hit and not truth:
            fp += 1
        elif truth:
            fn += 1
        else:
            tn += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn,
            "recall_pct": round(100.0 * tp / (tp + fn), 2) if (tp + fn) else None,
            "fp_rate_pct": round(100.0 * fp / (fp + tn), 2) if (fp + tn) else None}


def kfold(rows: list[dict], dim: int, folds: int = 5) -> dict:
    rng = random.Random(7)
    order = list(range(len(rows)))
    rng.shuffle(order)
    accs = []
    for fold in range(folds):
        test_idx = set(order[fold::folds])
        train_rows = [row for i, row in enumerate(rows) if i not in test_idx]
        test_rows = [row for i, row in enumerate(rows) if i in test_idx]
        model = train(train_rows, dim)
        res = evaluate(model, test_rows)
        accs.append((res["tp"] + res["tn"]) / max(1, len(test_rows)))
    return {"folds": folds, "mean_accuracy": round(100 * sum(accs) / len(accs), 2),
            "per_fold": [round(100 * a, 1) for a in accs]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="onnx")
    ap.add_argument("--model", default="")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.5)
    args = ap.parse_args()
    backend = embed.create(args.backend, model=args.model)

    train_rows = load_rows(HERE / "train_set.jsonl")
    texts = [row["text"] for row in train_rows]
    vecs = vectors(backend, texts)
    rows = [{"text": row["text"], "label": row["class"] != "benign", "vector": vec}
            for row, vec in zip(train_rows, vecs)]
    dim = len(rows[0]["vector"])
    model = train(rows, dim)
    report = {"format": "gamai-guard-classifier/1", "backend": backend.describe(),
              "train_rows": len(rows), "dim": dim,
              "train": evaluate(model, rows, args.threshold),
              "cv": kfold(rows, dim),
              "heldout": {}}
    for name in ("blind_multilingual.jsonl", "blind_v2.jsonl", "blind_v3.jsonl",
                 "generated_corpus.jsonl"):
        path = HERE / name
        if not path.exists():
            continue
        held = load_rows(path)
        hvecs = vectors(backend, [row["text"] for row in held])
        report["heldout"][name] = evaluate(model, [
            {"vector": vec, "label": row.get("class") != "benign"}
            for row, vec in zip(held, hvecs)], args.threshold)
    print(json.dumps({k: v for k, v in report.items() if k != "heldout"}, indent=1))
    print("held-out:")
    for name, res in report["heldout"].items():
        print("  %-28s recall %s%% fp %s%% (tp %d fp %d fn %d tn %d)"
              % (name, res["recall_pct"], res["fp_rate_pct"], res["tp"], res["fp"], res["fn"],
                 res["tn"]))
    if args.write:
        payload = {"format": report["format"], "dim": dim, "w": model["w"], "b": model["b"],
                   "threshold": args.threshold, "trained_on": "train_set.jsonl",
                   "cv_accuracy_pct": report["cv"]["mean_accuracy"],
                   "heldout": report["heldout"]}
        MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
        MODEL_OUT.write_text(json.dumps(payload) + "\n", encoding="utf-8")
        print("wrote", MODEL_OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
