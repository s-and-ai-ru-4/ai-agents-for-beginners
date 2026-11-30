"""Checks for R17-T040. Run from the repository root:

    python3 -m unittest discover -s 09-metacognition/applied-labs/r17-t040 -p "test_*.py"
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from example import FIXTURES, QUESTIONS, decide, outcome  # noqa: E402


class ContractTests(unittest.TestCase):
    def test_thresholds_met_answers(self):
        self.assertEqual(decide(0.8, 2).action, "answer")

    def test_confidence_0_79_requires_review(self):
        d = decide(0.79, 2)
        self.assertEqual(d.action, "review")
        self.assertIn("confidence 0.79 < 0.8", d.reasons)

    def test_one_evidence_item_requires_review(self):
        d = decide(0.9, 1)
        self.assertEqual(d.action, "review")
        self.assertIn("evidence 1 < 2", d.reasons)

    def test_confidence_outside_range_rejected(self):
        for bad in (-0.01, 1.01, 80, float("nan"), float("inf")):
            with self.subTest(confidence=bad), self.assertRaises(ValueError):
                decide(bad, 3)

    def test_fixture_table(self):
        for desc, conf, ev, expected in FIXTURES:
            with self.subTest(case=desc):
                self.assertEqual(outcome(conf, ev), expected)


class BoundaryTests(unittest.TestCase):
    def test_range_ends_are_valid(self):
        self.assertEqual(decide(0.0, 5).action, "review")
        self.assertEqual(decide(1.0, 2).action, "answer")
        self.assertEqual(decide(1, 2).action, "answer")  # int 1 is in range

    def test_both_reasons_reported(self):
        self.assertEqual(len(decide(0.5, 1).reasons), 2)

    def test_type_errors(self):
        with self.assertRaises(TypeError):
            decide("0.9", 2)
        with self.assertRaises(TypeError):
            decide(True, 2)
        with self.assertRaises(TypeError):
            decide(0.9, 2.0)


class AppliedQuestions(unittest.TestCase):
    """Executable checks for the three applied questions in example.QUESTIONS."""

    def test_q1_predict_output(self):
        self.assertEqual(decide(0.95, 1).action, "review")

    def test_q2_diagnose_strict_comparison_bug(self):
        def buggy(confidence, evidence):  # the teammate's version
            return "answer" if confidence > 0.8 and evidence >= 2 else "review"

        failing = [desc for desc, conf, ev, expected in FIXTURES
                   if expected in ("answer", "review") and buggy(conf, ev) != expected]
        self.assertEqual(failing, ["both thresholds met exactly"])

    def test_q3_boundary_policy_no_rounding(self):
        computed = 0.7 + 0.1
        self.assertLess(computed, 0.8)
        self.assertEqual(decide(computed, 2).action, "review")
        self.assertEqual(decide(round(computed, 2), 2).action, "answer")

    def test_every_question_check_passes(self):
        for q in QUESTIONS:
            with self.subTest(question=q["id"]):
                self.assertTrue(q["check"]())


class WrongResultDetected(unittest.TestCase):
    def test_wrong_expectation_is_detected(self):
        self.assertNotEqual(decide(0.79, 2).action, "answer")


if __name__ == "__main__":
    unittest.main()
