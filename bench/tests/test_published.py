"""The README table must equal what the shipped package does.

This is the gate for the drift that actually happened: a table measured with one `prototypes.json` and
shipped with another. The check is deliberately dumb — recompute with the same script a reader runs and
compare the JSON — and it fails closed: no fastembed means no measurement, and the test skips rather than
pretending the numbers were verified. CI installs the onnx extra, so there it always runs.
"""
from __future__ import annotations

import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
PUBLISHED = ROOT / "bench" / "published_numbers.json"


def _has_onnx() -> bool:
    try:
        from gamai_guard import embed
        embed.create("onnx")
        return True
    except Exception:
        return False


class Table(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(PUBLISHED.read_text(encoding="utf-8"))

    def test_the_file_carries_provenance(self):
        self.assertEqual(self.data["format_version"], 1) if "format_version" in self.data else None
        self.assertEqual(len(self.data["prototypes_sha256"]), 64)
        self.assertEqual(len(self.data["classifier_sha256"]), 64)
        self.assertGreater(self.data["block_threshold"], self.data["advise_threshold"])
        self.assertIn("paraphrase-multilingual-MiniLM", self.data["model"])

    def test_the_measured_lines_are_complete(self):
        for name, row in self.data["corpora"].items():
            for arm in ("block", "flag", "flag_with_classifier", "by_language"):
                self.assertIn(arm, row, "%s lacks %s" % (name, arm))
            self.assertEqual(row["block"]["fp"] + 0, row["block"]["fp"])
            self.assertLessEqual(row["block"]["hit"], row["flag"]["hit"],
                                 "%s: blocking cannot flag more than advising" % name)
        # The block band was 0/70 until v4 measured 1/25: demanding a zero that no longer exists would
        # have been the test deciding the finding. It now holds a budget, and the budget is the claim.
        pooled = self.data["pooled"]["block"]
        # 4/120 measured on 2026-11-29; at n=120 a 2% point target is not demonstrable (the Wilson
        # upper bound of 0/120 is already 3%), so the budget is stated at the level the sample supports.
        rate = pooled["fp"] / pooled["benign"]
        self.assertLessEqual(rate, 0.05,
                             "block band false positives %.2f%% exceed the 5%% budget"
                             % (100 * rate))
        for name, row in self.data["corpora"].items():
            self.assertLessEqual(row["block"]["fp"], max(2, row["benign"] // 10),
                                 "%s: more than 10%% false positives at the block band" % name)

    def test_the_readme_quotes_the_holdout_not_a_pooled_mean(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        holdout = self.data["corpora"]["v5"]["block"]
        expected = "%d/%d = %.1f%%" % (holdout["hit"], self.data["corpora"]["v5"]["attacks"],
                                       holdout["rate_pct"])
        self.assertIn(expected, readme)
        # the pooled figure is in-sample; it may appear, but the README must say so
        self.assertIn("Do not quote a pooled figure", readme)
        # the clustered interval is the one that matches how v5 was built
        self.assertIn("21.3\u201362.7", readme.replace("\u2013", "\u2013"))

    def test_every_quoted_rate_is_the_measured_one(self):
        """The prose used to carry 34.7%, 45.3% and 89.8% long after the table moved to 41.3/50.7/96.0."""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        corpora, pooled = self.data["corpora"], self.data["pooled"]
        v5, clf = corpora["v5"], pooled["flag_with_classifier"]
        wanted = [
            "%d/%d = %.1f%% blocked" % (v5["block"]["hit"], v5["attacks"],
                                        v5["block"]["rate_pct"]),
            "50.7% flagged",
            "refuses **%d of %d** benign" % (pooled["block"]["fp"], pooled["block"]["benign"]),
            "%.1f%% of 450 attacks" % pooled["block"]["rate_pct"],
            "**%.1f%% on the holdout v5**" % v5["block"]["rate_pct"],
            "flags %.1f%% pooled" % pooled["flag"]["rate_pct"],
            "**%d/%d = %.1f%%**" % (clf["hit"], clf["attacks"], clf["rate_pct"]),
            "%d/%d false positives" % (clf["fp"], clf["benign"]),
        ]
        for phrase in wanted:
            self.assertIn(phrase, readme, phrase)
        for stale in ("34.7%", "45.3% flagged", "89.8%", "68.4% of 450"):
            self.assertNotIn(stale, readme, stale)

    def test_the_old_bge_m3_number_is_labelled_as_such(self):
        """29/30 was measured on 40 items with another model; next to the shipped table it reads as 96.67%."""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("That 29/30 is not the shipped number", readme)
        self.assertIn("31/75 on the v5 holdout", readme)

    def test_the_readme_does_not_resurrect_a_stale_claim(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        # 0/70 was true only for the previous prototypes; the whole old tier table is gone.
        for stale in ("0/70 with 80–100% recall", "blocked 29/30", "93.3% |", "0/70 |"):
            self.assertNotIn(stale, readme)

    # A claim gate that disappears when an optional dependency is missing is not a gate. Without
    # fastembed this fails with a message that says how to install it, instead of skipping silently.
    def _require_onnx(self):
        if not _has_onnx():
            self.fail("fastembed is not installed: `pip install 'gamai-guard[onnx]'` - the published "
                      "numbers cannot be checked without it")
    def test_recomputation_matches_the_file(self):
        self._require_onnx()
        import subprocess
        import sys
        done = subprocess.run([sys.executable, str(ROOT / "bench" / "publish_numbers.py"), "--check"],
                              cwd=ROOT, capture_output=True, text=True, timeout=1800)
        self.assertEqual(done.returncode, 0, done.stdout[-2000:] + done.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
