"""Automated unit tests for the R17-T060 action receipt concept example."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parent
if str(_LAB_DIR) not in sys.path:
    sys.path.insert(0, str(_LAB_DIR))

import example  # noqa: E402


class TestActionReceiptConcept(unittest.TestCase):
    """Tests covering receipt creation, verification, tampering, and recovery."""

    def test_valid_receipt_creation_and_verification(self) -> None:
        receipt = example.create_action_receipt(example.SAMPLE_ACTION)
        self.assertEqual(
            receipt["canonical_json"],
            '{"action_id":"act-001","action_name":"book_flight","arguments":{"destination":"LAX","flight":"QF11","origin":"SYD","seats":2}}',
        )
        self.assertTrue(receipt["sha256_digest"].startswith("sha256:"))
        self.assertEqual(len(receipt["sha256_digest"]), 7 + 64)
        self.assertTrue(receipt["simulated"])
        self.assertIn("NOT a digital signature", receipt["security_warning"])

        verification = example.verify_action_receipt(
            receipt, trusted_digest=receipt["sha256_digest"]
        )
        self.assertTrue(verification["valid"])
        self.assertTrue(verification["matches_receipt_digest"])
        self.assertTrue(verification["matches_trusted_digest"])

    def test_reordered_keys_preserve_digest(self) -> None:
        r1 = example.create_action_receipt(example.SAMPLE_ACTION)
        r2 = example.create_action_receipt(example.REORDERED_SAMPLE_ACTION)
        self.assertEqual(r1["canonical_json"], r2["canonical_json"])
        self.assertEqual(r1["sha256_digest"], r2["sha256_digest"])
        self.assertTrue(
            example.verify_action_receipt(
                r2, trusted_digest=r1["sha256_digest"]
            )["valid"]
        )

    def test_changed_argument_invalidates_verification(self) -> None:
        receipt = example.create_action_receipt(example.SAMPLE_ACTION)
        tampered = copy.deepcopy(receipt)
        tampered["action_record"]["arguments"]["seats"] = 3

        res_untrusted = example.verify_action_receipt(tampered)
        self.assertFalse(res_untrusted["valid"])
        self.assertFalse(res_untrusted["matches_receipt_digest"])
        self.assertIn("Tampering detected", res_untrusted["reason"])

        # Recomputing sha256_digest after editing arguments is self-consistent
        # unless checked against an independently pinned trusted_digest.
        resigned_hash = example.create_action_receipt(tampered["action_record"])
        self.assertTrue(example.verify_action_receipt(resigned_hash)["valid"])
        res_trusted = example.verify_action_receipt(
            resigned_hash, trusted_digest=receipt["sha256_digest"]
        )
        self.assertFalse(res_trusted["valid"])
        self.assertFalse(res_trusted["matches_trusted_digest"])

    def test_missing_digest_rejected(self) -> None:
        with self.assertRaises(example.ReceiptError) as ctx_none:
            example.verify_action_receipt({"action_record": example.SAMPLE_ACTION})
        self.assertEqual(ctx_none.exception.error_code, "missing_digest")

        with self.assertRaises(example.ReceiptError) as ctx_null:
            example.verify_action_receipt(
                {"action_record": example.SAMPLE_ACTION, "sha256_digest": None}
            )
        self.assertEqual(ctx_null.exception.error_code, "missing_digest")

    def test_malformed_receipt_rejected(self) -> None:
        malformed_cases = [
            (None, "invalid_receipt_type"),
            ("not a dict", "invalid_receipt_type"),
            ({"sha256_digest": "sha256:" + "0" * 64}, "missing_action_record"),
            (
                {
                    "action_record": example.SAMPLE_ACTION,
                    "sha256_digest": "sha256:bad",
                },
                "invalid_digest_format",
            ),
        ]
        for bad_receipt, expected_code in malformed_cases:
            with self.subTest(bad_receipt=bad_receipt):
                with self.assertRaises(example.ReceiptError) as ctx:
                    example.verify_action_receipt(bad_receipt)
                self.assertEqual(ctx.exception.error_code, expected_code)

        valid_receipt = example.create_action_receipt(example.SAMPLE_ACTION)
        with self.assertRaises(example.ReceiptError) as ctx_trusted:
            example.verify_action_receipt(valid_receipt, trusted_digest="bad-hash")
        self.assertEqual(ctx_trusted.exception.error_code, "invalid_trusted_digest")

    def test_empty_and_invalid_input_types_rejected(self) -> None:
        invalid_actions = [
            ({}, "empty_action_record"),
            (None, "invalid_action_type"),
            (123, "invalid_action_type"),
            (["book_flight"], "invalid_action_type"),
            ({"arguments": {}}, "invalid_action_name"),
            ({"action_name": "   ", "arguments": {}}, "invalid_action_name"),
            ({"action_name": "book_flight"}, "invalid_arguments"),
            ({"action_name": "book_flight", "arguments": ["SYD"]}, "invalid_arguments"),
            (
                {"action_name": "book_flight", "arguments": {}, "action_id": ""},
                "invalid_action_id",
            ),
            (
                {"action_name": "book_flight", "arguments": {"x": float("nan")}},
                "non_serializable_action",
            ),
        ]
        for bad_action, expected_code in invalid_actions:
            with self.subTest(bad_action=bad_action):
                with self.assertRaises(example.ReceiptError) as ctx:
                    example.create_action_receipt(bad_action)  # type: ignore[arg-type]
                self.assertEqual(ctx.exception.error_code, expected_code)

    def test_boundary_cases_optional_action_id_empty_args_and_utf8(self) -> None:
        # Optional action_id omitted and empty arguments mapping
        minimal = example.create_action_receipt(
            {"action_name": "ping", "arguments": {}}
        )
        self.assertNotIn("action_id", minimal["action_record"])
        self.assertEqual(
            minimal["canonical_json"],
            '{"action_name":"ping","arguments":{}}',
        )
        self.assertTrue(example.verify_action_receipt(minimal)["valid"])

        # action_id explicitly None is treated as omitted
        none_id = example.create_action_receipt(
            {"action_id": None, "action_name": "ping", "arguments": {}}
        )
        self.assertEqual(none_id["sha256_digest"], minimal["sha256_digest"])

        # UTF-8 non-ASCII characters preserved deterministically
        utf8_action = {
            "action_name": "send_note",
            "arguments": {"city": "São Paulo", "note": "café"},
        }
        utf8_receipt = example.create_action_receipt(utf8_action)
        self.assertIn("café", utf8_receipt["canonical_json"])
        self.assertTrue(example.verify_action_receipt(utf8_receipt)["valid"])

    def test_recovery_after_invalid_input(self) -> None:
        recovery = example.demonstrate_recovery(
            invalid_action={"action_name": "book_flight"},
            corrected_action=example.SAMPLE_ACTION,
        )
        self.assertEqual(
            recovery["initial_rejected_error"]["error_code"], "invalid_arguments"
        )
        self.assertTrue(recovery["recovered_successfully"])
        self.assertTrue(recovery["recovered_verification"]["valid"])

    def test_concept_demo_and_cli_flows(self) -> None:
        demo = example.run_concept_demo()
        self.assertTrue(demo["original_verification"]["valid"])
        self.assertTrue(demo["reordered_digest_preserved"])
        self.assertTrue(demo["reordered_verification"]["valid"])
        self.assertFalse(demo["tampered_verification"]["valid"])
        self.assertTrue(demo["recovery_demonstration"]["recovered_successfully"])

        # CLI create & verify
        out_create = io.StringIO()
        with contextlib.redirect_stdout(out_create):
            code_create = example.main(
                ["--action-json", json.dumps(example.SAMPLE_ACTION)]
            )
        self.assertEqual(code_create, 0)
        created = json.loads(out_create.getvalue())

        out_verify = io.StringIO()
        with contextlib.redirect_stdout(out_verify):
            code_verify = example.main(
                [
                    "--verify-json",
                    json.dumps(created),
                    "--trusted-digest",
                    created["sha256_digest"],
                ]
            )
        self.assertEqual(code_verify, 0)
        self.assertTrue(json.loads(out_verify.getvalue())["valid"])

        # CLI failure on invalid empty input -> exit 1
        err_empty = io.StringIO()
        with contextlib.redirect_stderr(err_empty):
            code_empty = example.main(["--action-json", "{}"])
        self.assertEqual(code_empty, 1)
        self.assertEqual(
            json.loads(err_empty.getvalue())["error_code"], "empty_action_record"
        )

        # CLI recovery on valid input -> exit 0
        out_recover = io.StringIO()
        with contextlib.redirect_stdout(out_recover):
            code_recover = example.main(
                ["--action-json", '{"action_name": "lookup_flights", "arguments": {"origin": "SYD", "destination": "LAX"}}']
            )
        self.assertEqual(code_recover, 0)
        self.assertTrue(json.loads(out_recover.getvalue())["sha256_digest"].startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
