import os
import subprocess
import sys
import unittest
from dataclasses import fields

from example import CONCEPT_MAP, ConfidenceRangeError, Decision, decide

HERE = os.path.dirname(os.path.abspath(__file__))

# (confidence, evidence_count, expected action, expected reason)
TABLE = [
    (0.80, 2, "answer", "thresholds_met"),                       # exact boundary answers
    (0.95, 5, "answer", "thresholds_met"),
    (1.00, 2, "answer", "thresholds_met"),                       # upper bound is valid
    (0.79, 2, "review", "low_confidence"),                       # just below threshold
    (0.90, 1, "review", "insufficient_evidence"),                # one evidence item
    (0.79, 1, "review", "low_confidence+insufficient_evidence"),
    (0.90, 0, "review", "insufficient_evidence"),
    (0.00, 2, "review", "low_confidence"),                       # lower bound is valid
]

# Exact first lines printed by `python3 example.py`.
EXPECTED_LINES = [
    "strong | confidence=0.92 | evidence=3 | answer | thresholds_met",
    "boundary | confidence=0.80 | evidence=2 | answer | thresholds_met",
    "just_below | confidence=0.79 | evidence=2 | review | low_confidence",
    "one_evidence | confidence=0.95 | evidence=1 | review | insufficient_evidence",
    "both_weak | confidence=0.50 | evidence=0 | review | low_confidence+insufficient_evidence",
    "invalid | confidence=1.20 | evidence=2 | REJECTED | confidence 1.2 outside 0..1",
]

# Used only to prove that a deliberately wrong expectation makes the suite fail.
if os.environ.get("R17_T050_BREAK") == "1":
    TABLE[0] = (0.80, 2, "review", "thresholds_met")


class TestDecide(unittest.TestCase):
    def test_decision_table(self):
        for confidence, evidence, action, reason in TABLE:
            with self.subTest(confidence=confidence, evidence=evidence):
                d = decide(confidence, evidence)
                self.assertEqual((d.action, d.reason), (action, reason))

    def test_rejects_out_of_range_confidence(self):
        for bad in (-0.01, 1.01, 2, float("nan"), float("inf")):
            with self.subTest(confidence=bad):
                with self.assertRaises(ConfidenceRangeError):
                    decide(bad, 2)

    def test_rejects_bad_confidence_types(self):
        for bad in ("0.9", None, True):
            with self.subTest(confidence=bad):
                with self.assertRaises(TypeError):
                    decide(bad, 2)

    def test_rejects_bad_evidence_count(self):
        for bad in (-1, 1.5, "2", None):
            with self.subTest(evidence=bad):
                with self.assertRaises(ValueError):
                    decide(0.9, bad)


class TestConcept(unittest.TestCase):
    def test_concept_map_covers_every_public_input_and_output(self):
        for field in fields(Decision):                      # every output field
            self.assertIn(field.name, CONCEPT_MAP)
        for key in ("answer", "review", "ConfidenceRangeError"):  # every outcome
            self.assertIn(key, CONCEPT_MAP)
        for meaning in CONCEPT_MAP.values():
            self.assertTrue(meaning.strip())

    def test_example_invocation_output(self):
        proc = subprocess.run([sys.executable, "example.py"], cwd=HERE,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        lines = proc.stdout.splitlines()
        self.assertEqual(lines[:len(EXPECTED_LINES)], EXPECTED_LINES)
        self.assertIn("Concept map:", lines)


@unittest.skipIf(os.environ.get("R17_T050_BREAK") == "1", "meta-test: avoid recursion")
class TestDeliberateFailure(unittest.TestCase):
    def test_wrong_expected_result_fails_suite(self):
        env = dict(os.environ, R17_T050_BREAK="1")
        proc = subprocess.run([sys.executable, "-m", "unittest", "test_example.TestDecide"],
                              cwd=HERE, env=env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()