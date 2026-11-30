import os
import subprocess
import sys
import unittest

from example import (ConfidenceRangeError, MOCK_LIMITS, ServiceError,
                     decide, local_adapter, route)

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

# Used only to prove that a deliberately wrong expectation makes the suite fail.
if os.environ.get("R17_T055_BREAK") == "1":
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


class TestRoute(unittest.TestCase):
    def test_fixture_routes(self):
        expected = {
            "high": "answer",
            "exact_threshold": "answer",
            "just_below": "review",
            "one_evidence": "review",
        }
        for query, action in expected.items():
            with self.subTest(query=query):
                self.assertEqual(route(query).action, action)

    def test_unknown_query_fails_closed(self):
        d = route("nope")
        self.assertEqual((d.action, d.reason), ("review", "service_unavailable"))

    def test_out_of_range_from_service_is_rejected(self):
        with self.assertRaises(ConfidenceRangeError):
            route("out_of_range")

    def test_service_is_injectable_callable(self):
        calls = []

        def fake(query):
            calls.append(query)
            return {"confidence": 0.9, "evidence": ["a", "b"]}

        self.assertEqual(route("anything", service=fake).action, "answer")
        self.assertEqual(calls, ["anything"])

    def test_service_error_and_malformed_responses_fail_closed(self):
        def broken(query):
            raise ServiceError("down")

        self.assertEqual(route("q", service=broken).reason, "service_unavailable")
        self.assertEqual(route("q", service=lambda q: {"confidence": 0.9}).reason, "malformed_response")
        self.assertEqual(route("q", service=lambda q: None).reason, "malformed_response")
        self.assertEqual(
            route("q", service=lambda q: {"confidence": 0.9, "evidence": "ab"}).reason,
            "malformed_response")

    def test_adapter_is_deterministic_and_limits_documented(self):
        self.assertEqual(local_adapter("high"), local_adapter("high"))
        self.assertGreaterEqual(len(MOCK_LIMITS), 3)


@unittest.skipIf(os.environ.get("R17_T055_BREAK") == "1", "meta-test: avoid recursion")
class TestDeliberateFailure(unittest.TestCase):
    def test_wrong_expected_result_fails_suite(self):
        env = dict(os.environ, R17_T055_BREAK="1")
        proc = subprocess.run([sys.executable, "-m", "unittest", "test_example.TestDecide"],
                              cwd=HERE, env=env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()