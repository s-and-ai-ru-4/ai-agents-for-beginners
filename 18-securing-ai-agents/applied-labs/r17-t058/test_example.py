"""Automated unit tests for the R17-T058 tamper-evident receipt lab."""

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


class TestTamperEvidentActionReceipts(unittest.TestCase):
    """Tests for canonicalization, SHA-256 verification, failure, and recovery."""

    def test_valid_receipt_creation_and_verification(self) -> None:
        receipt = example.create_receipt(example.DEFAULT_TRANSFER_ACTION)
        self.assertEqual(
            receipt["canonical_json"],
            '{"action":"transfer","amount":500,"to":"A"}',
        )
        self.assertEqual(
            receipt["digest"],
            "sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9",
        )
        self.assertTrue(receipt["integrity_only"])
        self.assertTrue(receipt["simulated"])
        self.assertIn("NOT a digital signature", receipt["authentication_warning"])

        verification = example.verify_receipt(
            receipt, expected_digest=receipt["digest"]
        )
        self.assertTrue(verification["valid"])
        self.assertTrue(verification["digest_matches_receipt"])
        self.assertTrue(verification["matches_expected_digest"])

    def test_reordered_json_keys_preserve_digest(self) -> None:
        r1 = example.create_receipt(example.DEFAULT_TRANSFER_ACTION)
        r2 = example.create_receipt(example.REORDERED_TRANSFER_ACTION)
        self.assertEqual(r1["canonical_json"], r2["canonical_json"])
        self.assertEqual(r1["digest"], r2["digest"])

        nested_a = {
            "action": "transfer",
            "meta": {"currency": "USD", "note": "book"},
            "amount": 500,
        }
        nested_b = {
            "amount": 500,
            "meta": {"note": "book", "currency": "USD"},
            "action": "transfer",
        }
        self.assertEqual(
            example.create_receipt(nested_a)["digest"],
            example.create_receipt(nested_b)["digest"],
        )

    def test_changed_action_argument_invalidates_verification(self) -> None:
        valid_receipt = example.create_receipt(example.DEFAULT_TRANSFER_ACTION)

        # Case A: Attacker changes amount from 500 to 501 without recomputing digest.
        tampered = copy.deepcopy(valid_receipt)
        tampered["action"]["amount"] = 501
        res_naive = example.verify_receipt(tampered)
        self.assertFalse(res_naive["valid"])
        self.assertFalse(res_naive["digest_matches_receipt"])
        self.assertIn("Tampering detected", res_naive["reason"])

        # Case B: Attacker edits amount AND recomputes receipt["digest"].
        # Shows why SHA-256 without a trusted expected_digest or signature fails
        # to authenticate origin; trusted expected_digest still catches the change.
        recomputed = example.create_receipt(tampered["action"])
        res_without_expected = example.verify_receipt(recomputed)
        self.assertTrue(res_without_expected["valid"])
        res_with_expected = example.verify_receipt(
            recomputed, expected_digest=valid_receipt["digest"]
        )
        self.assertFalse(res_with_expected["valid"])
        self.assertFalse(res_with_expected["matches_expected_digest"])

    def test_missing_action_data_rejected(self) -> None:
        with self.assertRaises(example.ReceiptValidationError) as ctx_action:
            example.create_receipt({"amount": 500, "to": "A"})
        self.assertEqual(ctx_action.exception.error_type, "missing_action_field")

        with self.assertRaises(example.ReceiptValidationError) as ctx_receipt:
            example.verify_receipt(
                {"digest": "sha256:" + "0" * 64}
            )
        self.assertEqual(ctx_receipt.exception.error_type, "missing_action_data")

    def test_invalid_and_malformed_receipts_rejected(self) -> None:
        malformed_receipts = [
            (None, "invalid_receipt_type"),
            (["not", "a", "dict"], "invalid_receipt_type"),
            ({"action": example.DEFAULT_TRANSFER_ACTION}, "missing_digest"),
            (
                {"action": example.DEFAULT_TRANSFER_ACTION, "digest": None},
                "missing_digest",
            ),
            (
                {"action": example.DEFAULT_TRANSFER_ACTION, "digest": "md5:1234"},
                "invalid_digest_format",
            ),
        ]
        for bad_receipt, expected_err in malformed_receipts:
            with self.subTest(bad_receipt=bad_receipt):
                with self.assertRaises(example.ReceiptValidationError) as ctx:
                    example.verify_receipt(bad_receipt)
                self.assertEqual(ctx.exception.error_type, expected_err)

        with self.assertRaises(example.ReceiptValidationError) as nan_ctx:
            example.create_receipt({"action": "transfer", "amount": float("nan")})
        self.assertEqual(nan_ctx.exception.error_type, "non_serializable_action")

        with self.assertRaises(example.ReceiptValidationError) as bad_expected_ctx:
            valid_receipt = example.create_receipt(example.DEFAULT_TRANSFER_ACTION)
            example.verify_receipt(valid_receipt, expected_digest="not-a-digest")
        self.assertEqual(
            bad_expected_ctx.exception.error_type, "invalid_expected_digest"
        )

    def test_empty_and_boundary_inputs(self) -> None:
        for empty_or_blank in (None, "raw string", {}, {"action": ""}, {"action": "   "}):
            with self.subTest(value=empty_or_blank):
                with self.assertRaises(example.ReceiptValidationError):
                    example.create_receipt(empty_or_blank)  # type: ignore[arg-type]

        minimal = example.create_receipt({"action": "ping"})
        self.assertTrue(example.verify_receipt(minimal)["valid"])

        zero_amount = example.create_receipt(
            {"action": "transfer", "amount": 0, "to": "A"}
        )
        self.assertTrue(example.verify_receipt(zero_amount)["valid"])

    def test_failure_and_recovery_sequence(self) -> None:
        sequence_result = example.process_action_sequence(
            [
                {"action": {"amount": 500, "to": "A"}},
                {"receipt": {"action": example.DEFAULT_TRANSFER_ACTION}},
                {
                    "receipt": {
                        "action": {"action": "transfer", "amount": 501, "to": "A"},
                        "digest": example.create_receipt(
                            example.DEFAULT_TRANSFER_ACTION
                        )["digest"],
                    }
                },
                {"action": example.DEFAULT_TRANSFER_ACTION},
            ]
        )
        self.assertEqual(sequence_result["total_steps"], 4)
        self.assertEqual(sequence_result["rejected_count"], 3)
        self.assertEqual(sequence_result["accepted_count"], 1)
        self.assertTrue(sequence_result["recovered_after_failure"])
        self.assertEqual(sequence_result["events"][0]["status"], "rejected")
        self.assertEqual(sequence_result["events"][2]["status"], "rejected")
        self.assertEqual(sequence_result["events"][3]["status"], "accepted")
        self.assertTrue(sequence_result["events"][3]["verification"]["valid"])

    def test_worked_demo_regression(self) -> None:
        demo = example.run_core_demo()
        self.assertTrue(demo["valid_verification"]["valid"])
        self.assertTrue(demo["digests_equal_on_reordered_keys"])
        self.assertTrue(demo["reordered_verification"]["valid"])
        self.assertFalse(demo["tampered_verification"]["valid"])
        self.assertTrue(demo["failure_and_recovery"]["recovered_after_failure"])

    def test_cli_normal_boundary_failure_and_recovery(self) -> None:
        # Normal: create receipt via CLI
        out_create = io.StringIO()
        with contextlib.redirect_stdout(out_create):
            code_create = example.main(
                ["--action-json", '{"to": "A", "amount": 500, "action": "transfer"}']
            )
        self.assertEqual(code_create, 0)
        receipt = json.loads(out_create.getvalue())

        # Normal: verify created receipt via CLI
        out_verify = io.StringIO()
        with contextlib.redirect_stdout(out_verify):
            code_verify = example.main(
                [
                    "--verify-json",
                    json.dumps(receipt),
                    "--expected-digest",
                    receipt["digest"],
                ]
            )
        self.assertEqual(code_verify, 0)
        self.assertTrue(json.loads(out_verify.getvalue())["valid"])

        # Failure: tampered amount via CLI -> exits 1
        tampered = copy.deepcopy(receipt)
        tampered["action"]["amount"] = 501
        err_tampered = io.StringIO()
        with contextlib.redirect_stderr(err_tampered):
            code_tampered = example.main(["--verify-json", json.dumps(tampered)])
        self.assertEqual(code_tampered, 1)
        self.assertFalse(json.loads(err_tampered.getvalue())["valid"])

        # Failure: empty/missing action JSON -> exits 1
        err_empty = io.StringIO()
        with contextlib.redirect_stderr(err_empty):
            code_empty = example.main(["--action-json", "{}"])
        self.assertEqual(code_empty, 1)
        self.assertEqual(json.loads(err_empty.getvalue())["error_type"], "empty_action")

        # Recovery: subsequent valid CLI call succeeds with exit 0
        out_recover = io.StringIO()
        with contextlib.redirect_stdout(out_recover):
            code_recover = example.main(
                ["--action-json", '{"action": "transfer", "amount": 250, "to": "B"}']
            )
        self.assertEqual(code_recover, 0)
        self.assertEqual(
            json.loads(out_recover.getvalue())["action"],
            {"action": "transfer", "amount": 250, "to": "B"},
        )

        # Failure: invalid CLI flag combination -> exits 2
        err_flags = io.StringIO()
        with contextlib.redirect_stderr(err_flags):
            with self.assertRaises(SystemExit) as exit_ctx:
                example.main(["--action-json", "{}", "--verify-json", "{}"])
        self.assertNotEqual(exit_ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
