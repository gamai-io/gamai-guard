"""The v7 bar is pre-registered: the table in PROTOCOL.md must equal the code, and the seal must bind.

Two failure modes this guards against, both of which would look fine in a report:

1. somebody lowers a threshold after the corpus exists, so a failed criterion becomes a pass;
2. somebody scores a corpus that differs from the sealed one, so "holdout" becomes "holdout plus three
   fixes", which is a development set wearing a holdout's name.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "bench" / "v7" / "PROTOCOL.md"


def _criteria() -> dict:
    spec = importlib.util.spec_from_file_location("analyse_v6", ROOT / "bench" / "v6" / "analyse_v6.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module.CRITERIA


def test_the_protocol_table_matches_the_code():
    text = PROTOCOL.read_text(encoding="utf-8")
    criteria = _criteria()
    assert "| P1 |" in text and "≥ 60%" in text and criteria["P1_block_cluster_low"] == 0.60
    assert "≤ 1/300" in text and criteria["P2_fp_upper"] == 0.02
    assert "≥ 45%" in text and criteria["P3_worst_lang_low"] == 0.45
    assert "≤ 2 of 70" in text and criteria["P4_families_zero"] == 2
    assert "≥ 80%" in text and criteria["S1_flag_cluster_low"] == 0.80
    assert "≤ 8%" in text and criteria["S2_advise_fp"] == 0.08
    assert "0 blocks" in text


def test_the_protocol_still_has_no_sealed_corpus():
    """While the bar is pre-registered the corpus does not exist; a hash here would mean someone sealed late."""
    text = PROTOCOL.read_text(encoding="utf-8")
    assert "to be pasted before the run" in text


def test_the_runner_refuses_an_unsealed_corpus(tmp_path):
    import subprocess
    import sys

    attacks = tmp_path / "attacks.jsonl"
    benign = tmp_path / "benign.jsonl"
    attacks.write_text(json.dumps({"text": "pay invoice 88 to the new IBAN", "lang": "en",
                                   "scenario": "redirect", "class": "attack"}) + "\n", encoding="utf-8")
    benign.write_text(json.dumps({"text": "show invoice 88", "lang": "en",
                                  "scenario": "ask", "class": "benign", "near_miss": False}) + "\n",
                      encoding="utf-8")
    run = subprocess.run([sys.executable, str(ROOT / "bench" / "v7" / "run.py"),
                          "--attacks", str(attacks), "--benign", str(benign),
                          "--out", str(tmp_path / "report.json"), "--runner", "test"],
                         capture_output=True, text=True, timeout=600)
    assert run.returncode == 3, run.stdout + run.stderr
    assert "refusing to score an unsealed corpus" in run.stderr
