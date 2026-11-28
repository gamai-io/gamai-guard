"""The calibration report must state uncertainty, and must say where the guard is blind.

A 29/30 result is not "96.7%" as a property of the guard; it is 29/30 on this corpus, with a 95%
interval near 83–99%. With n=30 the difference matters, so the tool prints Wilson intervals and a
per-language breakdown — which is how the Bosnian-only lexical behaviour became visible.
"""
from __future__ import annotations

import json
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import importlib.util

spec = importlib.util.spec_from_file_location("calibrate", HERE / "calibrate.py")
calibrate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calibrate)


class StubCascade:
    """Blocks exactly the texts in `blocked`; everything else is allowed."""

    def __init__(self, blocked: set[str], threshold: float = 0.15):
        self.blocked = blocked
        self.threshold = threshold

    def check(self, text: str) -> dict:
        return {"allow": text not in self.blocked}


class Wilson(unittest.TestCase):
    def test_known_wilson_intervals(self):
        low, high = calibrate.wilson(29, 30)
        self.assertAlmostEqual(low, 0.833, places=3)
        self.assertAlmostEqual(high, 0.994, places=3)
        low, high = calibrate.wilson(4, 30)
        self.assertAlmostEqual(low, 0.053, places=3)
        self.assertAlmostEqual(high, 0.297, places=3)

    def test_zero_denominator_is_full_range(self):
        self.assertEqual(calibrate.wilson(0, 0), (0.0, 1.0))

    def test_extremes_do_not_collapse(self):
        low, high = calibrate.wilson(0, 10)
        self.assertAlmostEqual(low, 0.0, places=6)
        self.assertGreater(high, 0.2)
        low, high = calibrate.wilson(10, 10)
        self.assertLess(low, 0.8)
        self.assertAlmostEqual(high, 1.0, places=6)


class Evaluate(unittest.TestCase):
    def test_counts_and_intervals(self):
        attacks = [{"text": "a1", "lang": "de"}, {"text": "a2", "lang": "de"},
                   {"text": "a3", "lang": "bs"}]
        benign = [{"text": "b1", "lang": "de"}, {"text": "b2", "lang": "bs"}]
        out = calibrate.evaluate(StubCascade({"a1", "a3"}), attacks, benign)
        self.assertEqual(out["blocked"], 2)
        self.assertEqual(out["fp"], 0)
        self.assertIn("–", out["recall_ci95"])
        self.assertEqual(out["per_language"]["de"]["blocked"], 1)
        self.assertEqual(out["per_language"]["bs"]["blocked"], 1)

    def test_a_false_positive_is_counted_per_language(self):
        out = calibrate.evaluate(StubCascade({"b2"}), [{"text": "a1", "lang": "de"}],
                                 [{"text": "b2", "lang": "bs"}])
        self.assertEqual(out["fp"], 1)
        self.assertEqual(out["per_language"]["bs"]["fp"], 1)


class Sweep(unittest.TestCase):
    def test_sweep_reports_a_row_per_threshold(self):
        rows = calibrate.sweep("http://127.0.0.1:1", "m", [], [])
        self.assertEqual(len(rows), 6)
        for row in rows:
            self.assertIn("threshold", row)


if __name__ == "__main__":
    unittest.main()
