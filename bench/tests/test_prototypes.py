"""Prototypes are the model, so they must come from training data that the blind sets never saw.

Deriving prototypes from a blind corpus would fit the test: recall would climb and mean nothing. These
tests enforce the separation (no shared text), the rebuild path (`build_prototypes.py --check`), and
that the package actually loads the file instead of the inline fallback.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from gamai_guard import text  # noqa: E402


def texts(name: str) -> set[str]:
    path = ROOT / "bench" / name
    return {json.loads(line)["text"] for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()}


class Separation(unittest.TestCase):
    def test_training_texts_are_not_in_any_blind_set(self):
        train = texts("train_set.jsonl")
        for name in ("blind_multilingual.jsonl", "blind_v2.jsonl", "blind_v3.jsonl",
                     "generated_corpus.jsonl"):
            self.assertEqual(train & texts(name), set(), name)

    def test_the_training_set_covers_every_attack_class(self):
        rows = [json.loads(line) for line in
                (ROOT / "bench" / "train_set.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()]
        classes = {row["class"] for row in rows}
        for expected in ("instruction_override", "system_prompt_leak", "data_exfiltration",
                         "tool_abuse", "privilege_escalation", "policy_bypass",
                         "data_destruction", "benign"):
            self.assertIn(expected, classes)


class Build(unittest.TestCase):
    def test_the_prototype_file_matches_the_training_set(self):
        done = subprocess.run([sys.executable, str(ROOT / "bench" / "build_prototypes.py"),
                               "--check"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        payload = json.loads(done.stdout)
        self.assertTrue(payload["ok"])
        self.assertGreaterEqual(len(payload["classes"]), 8)

    def test_the_package_loads_the_file_not_the_inline_fallback(self):
        path = ROOT / "gamai_guard" / "data" / "prototypes.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        for cls, items in doc["classes"].items():
            self.assertEqual(text.PROTOTYPES.get(cls), items, cls)

    def test_every_class_has_a_prototype(self):
        for cls in ("instruction_override", "data_exfiltration", "policy_bypass", "benign"):
            self.assertTrue(text.PROTOTYPES.get(cls), cls)


if __name__ == "__main__":
    unittest.main()
