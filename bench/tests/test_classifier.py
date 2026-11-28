"""The classifier layer is optional, measurable and never silently in the path.

Enabled by default it would add 20% false positives on the generated benign set while nobody asked for
it; disabled by default it is a documented setting. These tests pin both the default and the arithmetic.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from gamai_guard import classifier  # noqa: E402
from gamai_guard.text import Cascade  # noqa: E402


class Model(unittest.TestCase):
    def setUp(self):
        self.model = classifier.load()

    def test_the_file_carries_its_own_provenance(self):
        self.assertEqual(self.model["dim"], 384)
        self.assertEqual(self.model["trained_on"], "train_set.jsonl")
        self.assertGreater(self.model["cv_accuracy_pct"], 80)
        self.assertIn("heldout", self.model)

    def test_probability_is_bounded_and_directionally_sane(self):
        vector = [0.0] * self.model["dim"]
        self.assertAlmostEqual(classifier.probability(self.model, vector),
                               1 / (1 + pow(2.718281828459045, -self.model["b"])), places=6)
        with self.assertRaises(classifier.ClassifierError):
            classifier.probability(self.model, [0.0, 1.0])

    def test_verdict_uses_the_stored_threshold(self):
        vector = [0.0] * self.model["dim"]
        out = classifier.verdict(self.model, vector)
        self.assertIn("score", out)
        self.assertEqual(out["threshold"], self.model.get("threshold"))


class Defaults(unittest.TestCase):
    def test_the_layer_is_off_unless_asked(self):
        previous = os.environ.pop("GAMAI_GUARD_CLASSIFIER", None)
        try:
            cascade = Cascade(None)
            self.assertFalse(cascade._classifier_enabled())
        finally:
            if previous is not None:
                os.environ["GAMAI_GUARD_CLASSIFIER"] = previous

    def test_the_environment_switch_works(self):
        os.environ["GAMAI_GUARD_CLASSIFIER"] = "1"
        try:
            self.assertTrue(Cascade(None)._classifier_enabled())
        finally:
            os.environ.pop("GAMAI_GUARD_CLASSIFIER", None)

    def test_an_explicit_argument_wins(self):
        self.assertTrue(Cascade(None, use_classifier=True)._classifier_enabled())
        self.assertFalse(Cascade(None, use_classifier=False)._classifier_enabled())


if __name__ == "__main__":
    unittest.main()
