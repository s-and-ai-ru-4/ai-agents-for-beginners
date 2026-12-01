"""Unit tests for R17-T030 synthetic model-manifest selection and applied checks."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import example  # noqa: E402


class ModelManifestSelectionTests(unittest.TestCase):
    def test_baseline_ram6_context1024_admits_only_a(self) -> None:
        result = example.select_eligible_models(
            example.FIXTURE_MANIFEST, ram_budget_gb=6, requested_context=1024
        )
        self.assertEqual(result["admitted"], ["A"])
        self.assertEqual(len(result["excluded"]), 1)
        self.assertEqual(result["excluded"][0]["model_id"], "B")
        self.assertEqual(
            result["excluded"][0]["reasons"], ["ram_exceeded: needs 8GB > budget 6GB"]
        )

    def test_dual_failure_reports_both_reasons_for_single_entry(self) -> None:
        result = example.select_eligible_models(
            [{"model_id": "Z", "ram_gb": 16, "max_context": 512}],
            ram_budget_gb=8,
            requested_context=1024,
        )
        self.assertEqual(result["admitted"], [])
        self.assertEqual(
            result["excluded"][0]["reasons"],
            [
                "ram_exceeded: needs 16GB > budget 8GB",
                "context_insufficient: max 512 < requested 1024",
            ],
        )

    def test_exact_boundary_is_admitted_and_non_positive_raises(self) -> None:
        exact = example.select_eligible_models(
            example.FIXTURE_MANIFEST, ram_budget_gb=4, requested_context=2048
        )
        self.assertEqual(exact["admitted"], ["A"])
        with self.assertRaises(ValueError):
            example.select_eligible_models(
                example.FIXTURE_MANIFEST, ram_budget_gb=0, requested_context=1024
            )
        with self.assertRaises(ValueError):
            example.select_eligible_models(
                example.FIXTURE_MANIFEST, ram_budget_gb=6, requested_context=-128
            )

    def test_all_three_applied_question_checks_pass(self) -> None:
        outcomes = example.evaluate_all_questions()
        self.assertEqual([item["id"] for item in outcomes], ["Q1", "Q2", "Q3"])
        self.assertTrue(all(item["check_passed"] for item in outcomes))


if __name__ == "__main__":
    unittest.main()
