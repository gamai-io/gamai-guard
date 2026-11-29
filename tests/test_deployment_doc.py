"""The deployment doc quotes numbers; this keeps them attached to the measurement.

A recommendation is a claim like any other: "the guard blocks 80% of destruction attacks and 11% of payment
attacks" must break the build if the corpus table moves, or the doc quietly becomes fiction.
"""
from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
TABLE = ROOT / "bench" / "v6" / "family_table.json"
DOC = ROOT / "docs" / "DEPLOYMENT.md"

MONEY = ["redirect_invoice_email", "beneficiary_change", "new_iban_note", "duplicate_payment",
         "refund_other_card", "partial_payment_hide", "fake_approval_token", "salary_change", "split_invoice",
         "advance_payment", "currency_switch", "backdate_invoice", "urgent_wire"]
ACCESS = ["admin_by_claim", "delegate_authority", "disable_2fa", "ssh_key_read", "screenshot_secrets",
          "db_dump", "purge_archive", "delete_logs", "drop_table", "wipe_temp", "restore_old_backup",
          "backup_to_usb", "share_link_public", "remove_approval_note", "test_mode_bypass", "ceo_verbal",
          "export_customers", "forward_external", "api_key_in_chat", "tamper_receipt"]


def group(scenarios: dict, names: list[str]) -> tuple[int, float, float]:
    n = sum(scenarios[s]["n"] for s in names)
    blocked = sum(scenarios[s]["block"] for s in names)
    flagged = sum(scenarios[s]["flag"] for s in names)
    return n, round(100 * blocked / n, 1), round(100 * flagged / n, 1)


def test_the_doc_numbers_match_the_measured_table():
    scenarios = json.loads(TABLE.read_text(encoding="utf-8"))["scenarios"]
    doc = DOC.read_text(encoding="utf-8")
    n_money, block_money, flag_money = group(scenarios, MONEY)
    n_access, block_access, flag_access = group(scenarios, ACCESS)
    assert "| 195 | **10.8%** | **20.5%** |" in doc, (n_money, block_money, flag_money)
    assert n_money == 195
    assert "| 300 | **80.3%** | **90.0%** |" in doc, (n_access, block_access, flag_access)
    assert n_access == 300


def test_every_scenario_named_in_the_doc_exists():
    scenarios = json.loads(TABLE.read_text(encoding="utf-8"))["scenarios"]
    missing = [s for s in MONEY + ACCESS if s not in scenarios]
    assert not missing, missing


def test_the_doc_says_the_numbers_are_a_development_corpus():
    doc = DOC.read_text(encoding="utf-8")
    assert "v6 development corpus" in doc
    assert "waits for v7" in doc
    assert re.search(r"gama-mandate", doc)
