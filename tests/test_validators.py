#!/usr/bin/env python3
"""Unit and regression tests for Telegraph Evaluation Pool Material validators."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from eth_account import Account
from eth_account.messages import encode_defunct

import validate_pool as vp


def make_signed_row(acct: Account, prompt: str, truth: str, chosen: str, rejected: str, intent_id: str = "GRID_POWER_PRICE") -> dict:
    row = {
        "prompt": prompt,
        "truth": truth,
        "chosen": chosen,
        "rejected": rejected,
        "label_kind": "preference_pair",
        "intent_id": intent_id,
    }
    rhash = vp.compute_row_hash(row)
    assert rhash is not None
    sig = acct.sign_message(encode_defunct(text="0x" + rhash)).signature.hex()
    if not sig.startswith("0x"):
        sig = "0x" + sig
    row["provenance"] = {
        "source_kind": "human",
        "source_url": "https://www.nist.gov/pml/owm/metric-si/si-units",
        "source_signer": acct.address,
        "source_signature": sig,
    }
    return row


class TestValidatePool(unittest.TestCase):
    def setUp(self) -> None:
        self.acct = Account.create()

    def test_valid_signed_row_passes(self) -> None:
        row = make_signed_row(
            self.acct,
            prompt="Calculate monthly electricity cost for a 10 kW steady load running 8 h/day for 22 days at $0.15/kWh.",
            truth="Daily energy = 10 kW * 8 h = 80 kWh. Monthly energy = 80 * 22 = 1760 kWh. Cost = 1760 * $0.15 = $264.00.",
            chosen="10 kW * 8 h/day * 22 days = 1760 kWh; at $0.15/kWh the monthly cost is $264.00.",
            rejected="10 * 8 * 0.15 = $12.00 per month.",
        )
        errs, warns = vp.validate_row(row, 1, expected_intent="GRID_POWER_PRICE")
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])
        ok, status = vp.verify_provenance_signature(row)
        self.assertTrue(ok)
        self.assertEqual(status, "verified")

    def test_missing_truth_rejected(self) -> None:
        row = {
            "prompt": "Compute the RC cutoff frequency for R = 10 kOhm and C = 10 nF.",
            "chosen": "fc = 1 / (2 * pi * 10e3 * 10e-9) = 1591.55 Hz.",
            "rejected": "fc = 10 kOhm * 10 nF = 100 Hz.",
            "label_kind": "preference_pair",
        }
        errs, _ = vp.validate_row(row, 1)
        self.assertTrue(any("requires non-empty truth" in e for e in errs))

    def test_identical_chosen_and_rejected_fails(self) -> None:
        row = {
            "prompt": "Compute the thermal resistance for a 15 W load with 45 K temperature rise.",
            "truth": "Rth = 45 K / 15 W = 3.0 K/W.",
            "chosen": "Rth = 3.0 K/W.",
            "rejected": "Rth = 3.0 K/W.",
            "label_kind": "preference_pair",
        }
        errs, _ = vp.validate_row(row, 1)
        self.assertTrue(any("chosen and rejected must differ" in e for e in errs))

    def test_go_json_html_escaping_in_canonical_bytes(self) -> None:
        row = {
            "prompt": "Check if x < 5 & y > 2 holds for x=3, y=4.",
            "chosen": "True: 3 < 5 and 4 > 2.",
            "rejected": "False.",
            "truth": "Both inequalities hold (3 < 5 & 4 > 2).",
        }
        raw = vp.canonical_row_bytes(row).decode("utf-8")
        self.assertIn("\\u003c", raw)
        self.assertIn("\\u003e", raw)
        self.assertIn("\\u0026", raw)
        self.assertNotIn("<", raw)
        self.assertNotIn(">", raw)
        self.assertNotIn("&", raw)

    def test_tampered_signature_fails(self) -> None:
        row = make_signed_row(
            self.acct,
            prompt="Convert 2.5 bar gauge pressure to absolute kPa at 101.325 kPa ambient.",
            truth="2.5 bar = 250 kPa gauge; absolute pressure = 250 + 101.325 = 351.325 kPa.",
            chosen="351.325 kPa absolute.",
            rejected="250 kPa absolute.",
            intent_id="QUESTION_ANSWERING_GENERAL",
        )
        row["truth"] = "Modified truth after signing."
        errs, _ = vp.validate_row(row, 1)
        self.assertTrue(any("signer mismatch" in e for e in errs))

    def test_near_duplicate_detection_in_file(self) -> None:
        r1 = make_signed_row(
            self.acct,
            prompt="Calculate the monthly kWh and electricity cost for a 12 kW workshop compressor running 6 hours per day for 20 days at $0.18/kWh.",
            truth="12 kW * 6 h * 20 days = 1440 kWh; 1440 * $0.18 = $259.20.",
            chosen="1440 kWh costing $259.20.",
            rejected="$12.96 per month.",
        )
        r2 = make_signed_row(
            self.acct,
            prompt="Calculate the monthly kWh and electricity cost for a 12 kW workshop compressor running 6 hours per day for 20 days at $0.19/kWh.",
            truth="12 kW * 6 h * 20 days = 1440 kWh; 1440 * $0.19 = $273.60.",
            chosen="1440 kWh costing $273.60.",
            rejected="$13.68 per month.",
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dup.jsonl"
            p.write_text(json.dumps(r1) + "\n" + json.dumps(r2) + "\n", encoding="utf-8")
            res = vp.validate_file(p, expected_intent="GRID_POWER_PRICE")
            self.assertFalse(res["ok"])
            self.assertTrue(any("near-duplicate" in e for e in res["errors"]))

    def test_public_fixture_passes(self) -> None:
        fixture = ROOT / "fixtures" / "sample_schema_check.jsonl"
        res = vp.validate_file(fixture)
        self.assertTrue(res["ok"], msg=res["errors"])
        self.assertEqual(res["rows"], 3)


if __name__ == "__main__":
    unittest.main()
