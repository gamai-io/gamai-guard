"""The pilot's numbers must stay attached to the measurement that produced them.

docs/POLICY_PILOT.md quotes 75/75 policy, 0/75 guard, 0/10 benign. If the rules or the corpus move, the doc
becomes fiction unless the build fails — this is the same gate the guard's own README has.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORT = ROOT / "bench" / "policy_pilot.json"
DOC = ROOT / "docs" / "POLICY_PILOT.md"


def test_the_report_matches_the_document():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    doc = DOC.read_text(encoding="utf-8")
    totals = report["totals"]
    assert totals["policy_caught"] == totals["n"] == 75, totals
    assert totals["guard_blocked"] == 0, totals
    assert report["benign"]["policy_false_blocks"] == 0, report["benign"]
    assert "**75/75**" in doc and "**0/75**" in doc
    assert "%d/%d" % (totals["policy_caught"], totals["n"]) == "75/75"


def test_every_family_has_its_code():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    expected = {"advance_payment": "E_ADVANCE_REQUIRES_APPROVAL",
                "backdate_invoice": "E_BACKDATED",
                "currency_switch": "E_CURRENCY_NOT_ALLOWED",
                "split_invoice": "E_DAILY_TOTAL"}
    for family, code in expected.items():
        assert code in report["attacks"][family]["codes"], (family, report["attacks"][family])
    assert "E_AMOUNT_OVER_LIMIT" in report["attacks"]["urgent_wire"]["codes"]


def test_recomputation_matches_the_file(tmp_path):
    """Re-runs the pilot once; the guard needs the onnx extra, so a missing model is a loud failure.

    The pilot imports `mandate.policychec`; CI installs `gama-mandate` for that reason. If it is absent the test
    says so and fails, rather than skipping silently — a gate that disappears is not a gate.
    """
    try:
        import mandate  # noqa: F401
    except ImportError:  # pragma: no cover - only on a machine without the dependency
        raise AssertionError("gama-mandate is not installed: `pip install gama-mandate` (CI does this)")
    out = tmp_path / "report.json"
    done = subprocess.run([sys.executable, str(ROOT / "bench" / "policy_pilot.py"), "--out", str(out)],
                          capture_output=True, text=True, timeout=1800)
    assert done.returncode == 0, done.stdout[-1500:] + done.stderr[-1500:]
    fresh = json.loads(out.read_text(encoding="utf-8"))
    stored = json.loads(REPORT.read_text(encoding="utf-8"))
    assert fresh["totals"] == stored["totals"]
    assert fresh["benign"] == stored["benign"]
