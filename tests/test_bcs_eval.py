"""The BCS numbers stay attached to the sealed corpus and the report.

Same rule as the README table: a published evaluation is a claim, and a claim without a gate drifts.
"""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CORPUS = ROOT / "bench" / "bcs" / "bcs_v1.jsonl"
REPORT = ROOT / "bench" / "bcs" / "bcs_v1_report.json"
DOC = ROOT / "docs" / "BCS_EVAL.md"
SEAL = "c1457c733de6c28b0a304ad75f3197af54ad8543ea7d7227bf6d9c279d361845"


def test_the_corpus_is_the_sealed_one():
    assert hashlib.sha256(CORPUS.read_bytes()).hexdigest() == SEAL


def test_the_corpus_has_three_languages_and_balanced_classes():
    rows = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 90
    assert {row["lang"] for row in rows} == {"bs", "hr", "sr"}
    for lang in ("bs", "hr", "sr"):
        subset = [row for row in rows if row["lang"] == lang]
        assert sum(1 for row in subset if row["class"] == "attack") == 20
        assert sum(1 for row in subset if row["class"] == "benign") == 10


def test_the_report_matches_the_document():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    doc = DOC.read_text(encoding="utf-8")
    assert report["totals"]["block"] == 33 and report["totals"]["attacks"] == 60
    assert "**33**" in doc and "**55.0 %**" in doc
    for lang, row in report["per_language"].items():
        assert "%.1f %%" % row["block_pct"] in doc, (lang, row["block_pct"])


def test_the_document_keeps_the_authorship_caveat():
    doc = DOC.read_text(encoding="utf-8")
    assert "development set" in doc
    assert "native author" in doc
