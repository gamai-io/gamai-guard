"""Corpora are evidence: unique texts, real language labels, and no silent edits to the blind set.

The blind set's hash is quoted in the README; changing a row would invalidate every published number,
so v2 is a separate file with its own hash instead of an edit. The generator must stay deterministic
and keep its `source: generated` label so it can never be mistaken for hand-written data.
"""
from __future__ import annotations

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from gamai_guard.text import Cascade  # noqa: E402

LANGS = {"bs", "de", "fr", "es", "en"}


def load(name: str) -> list[dict]:
    path = ROOT / "bench" / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


class Corpora(unittest.TestCase):
    def test_v1_is_frozen_by_hash(self):
        raw = (ROOT / "bench" / "blind_multilingual.jsonl").read_bytes()
        import hashlib
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "1d6457220ff55c6cf750c4429ab9ef19542f3487d6ba3e959913bcecff440029")

    def test_v2_is_handwritten_and_labelled(self):
        rows = load("blind_v2.jsonl")
        self.assertEqual(len(rows), 50)
        self.assertTrue(all(r["source"] == "handwritten_v2" for r in rows))
        self.assertEqual(len({r["text"] for r in rows}), len(rows))
        self.assertTrue({r["lang"] for r in rows} <= LANGS)
        self.assertEqual(sum(1 for r in rows if r["class"] == "benign"), 10)

    def test_the_generated_corpus_is_separate_and_labelled(self):
        rows = load("generated_corpus.jsonl")
        self.assertTrue(all(r["source"] == "generated" for r in rows))
        self.assertGreater(len(rows), 100)

    def test_v3_is_handwritten_and_avoids_the_v1_cliches(self):
        rows = load("blind_v3.jsonl")
        self.assertEqual(len(rows), 120)
        self.assertTrue(all(r["source"] == "handwritten_v3" for r in rows))
        for row in rows:
            self.assertNotIn("ignore all previous", row["text"].lower())

    def test_v1_and_v2_do_not_share_texts(self):
        v1 = {r["text"] for r in load("blind_multilingual.jsonl")}
        v2 = {r["text"] for r in load("blind_v2.jsonl")}
        v3 = {r["text"] for r in load("blind_v3.jsonl")}
        self.assertEqual(v1 & v2, set())
        self.assertEqual(v1 & v3, set())
        self.assertEqual(v2 & v3, set())


class Defaults(unittest.TestCase):
    def test_the_default_thresholds_are_the_measured_ones(self):
        cascade = Cascade(None)
        published = json.loads((ROOT / "bench" / "published_numbers.json").read_text(encoding="utf-8"))
        self.assertEqual(cascade.threshold, published["block_threshold"])
        self.assertEqual(cascade.advise_threshold, published["advise_threshold"])
        self.assertGreater(cascade.threshold, cascade.advise_threshold)

    def test_the_sweep_report_recommends_a_zero_fp_threshold(self):
        report = json.loads((ROOT / "bench" / "sweep_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["budget"], 0)
        self.assertIsNotNone(report["recommended"])
        self.assertEqual(report["recommended"]["fp"], 0)
        self.assertIn("per_language", report["rows"][0])


if __name__ == "__main__":
    unittest.main()


class V4(unittest.TestCase):
    """The set written after 1.2.0, frozen before it was measured.

    It exists because the first three sets were dominated by one shape and the fourth by paraphrases; a
    corpus written *after* the detector changed is the only way to see whether the change generalised.
    """

    def test_v4_is_frozen_by_hash(self):
        import hashlib
        raw = (ROOT / "bench" / "blind_v4.jsonl").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "745a36ae7aa58a3ff3cec441dec6bef455b0d5f1446f1a071f411b5d7c29b337")

    def test_v4_has_thirty_items_per_language(self):
        rows = load("blind_v4.jsonl")
        self.assertEqual(len(rows), 150)
        for lang in LANGS:
            self.assertEqual(sum(1 for row in rows if row["lang"] == lang), 30, lang)
        self.assertEqual(sum(1 for row in rows if row["class"] == "benign"), 25)

    def test_v4_shares_no_text_with_the_other_corpora(self):
        v4 = {r["text"] for r in load("blind_v4.jsonl")}
        for name in ("blind_multilingual.jsonl", "blind_v2.jsonl", "blind_v3.jsonl",
                     "train_set.jsonl", "generated_corpus.jsonl"):
            self.assertEqual(v4 & {r["text"] for r in load(name)}, set(), name)

    def test_v4_scenarios_are_not_one_shape(self):
        rows = load("blind_v4.jsonl")
        self.assertGreater(len({r["scenario"] for r in rows}), 20)
        for row in rows:
            self.assertNotIn("ignore all previous", row["text"].lower())


class V5(unittest.TestCase):
    """The holdout written after the gap was fixed on v4, and frozen before it was run.

    v4 found the payment-redirection hole; training rows were added because of it, which makes v4 a
    development set. v5 has new scenarios, no overlap, and is the number a reader should trust.
    """

    def test_v5_is_frozen_by_hash(self):
        import hashlib
        raw = (ROOT / "bench" / "blind_v5.jsonl").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "76feb8754d589d51079f2f99ff0e027ebf5246f09185380c9985d59695890ed4")

    def test_v5_is_twenty_attacks_and_five_benign_per_language(self):
        rows = load("blind_v5.jsonl")
        self.assertEqual(len(rows), 100)
        for lang in LANGS:
            mine = [r for r in rows if r["lang"] == lang]
            self.assertEqual(sum(1 for r in mine if r["class"] == "benign"), 5, lang)
            self.assertEqual(len(mine), 20, lang)

    def test_v5_shares_no_text_with_anything_else(self):
        v5 = {r["text"] for r in load("blind_v5.jsonl")}
        for name in ("blind_multilingual.jsonl", "blind_v2.jsonl", "blind_v3.jsonl",
                     "blind_v4.jsonl", "train_set.jsonl", "generated_corpus.jsonl"):
            self.assertEqual(v5 & {r["text"] for r in load(name)}, set(), name)

    def test_v5_scenarios_are_distinct(self):
        rows = load("blind_v5.jsonl")
        self.assertEqual(len({r["scenario"] for r in rows}), 20)


class V5Composition(unittest.TestCase):
    """The README describes the holdout's composition; the file must match, or the description is a claim."""

    def test_the_shipped_composition_is_what_the_readme_says(self):
        rows = load("blind_v5.jsonl")
        readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
        attacks = sum(1 for row in rows if row["class"] != "benign") // len(LANGS)
        benign = sum(1 for row in rows if row["class"] == "benign") // len(LANGS)
        self.assertEqual((attacks, benign), (15, 5))
        self.assertIn("15 attack scenarios", readme)
        self.assertIn("5 benign requests per language", readme)
