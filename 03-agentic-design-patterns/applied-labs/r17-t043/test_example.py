"""Checks for R17-T043. Run from the repository root:

    python3 -m unittest discover -s 03-agentic-design-patterns/applied-labs/r17-t043 -p "test_*.py"
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from example import FALLBACK, FIXTURES, Router, keyword_detector  # noqa: E402


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.router = Router()

    def test_help_goes_to_support(self):
        d = self.router.route("help")
        self.assertEqual((d.handler, d.chosen_rule), ("support", "help"))

    def test_calculate_goes_to_calculator(self):
        d = self.router.route("calculate")
        self.assertEqual((d.handler, d.chosen_rule), ("calculator", "calculate"))

    def test_unknown_goes_to_fallback(self):
        d = self.router.route("book a table")
        self.assertEqual((d.handler, d.chosen_rule), (FALLBACK, None))

    def test_ambiguous_follows_priority_and_logs_rule(self):
        d = self.router.route("help me calculate this")
        self.assertEqual(d.matched_rules, ("help", "calculate"))
        self.assertEqual(d.chosen_rule, "help")
        self.assertEqual(d.handler, "support")
        self.assertIn("priority picks 'help'", d.reason)
        self.assertIs(self.router.audit_log[-1], d)

    def test_fixture_table(self):
        for text, handler, rule in FIXTURES:
            with self.subTest(text=text):
                d = Router().route(text)
                self.assertEqual((d.handler, d.chosen_rule), (handler, rule))


class AuditTests(unittest.TestCase):
    def test_every_request_is_recorded_in_order(self):
        router = Router()
        for text in ("help", "calculate", "other"):
            router.route(text)
        self.assertEqual([d.request for d in router.audit_log], ["help", "calculate", "other"])
        self.assertEqual([d.handler for d in router.audit_log],
                         ["support", "calculator", FALLBACK])

    def test_changing_priority_changes_the_choice(self):
        router = Router(rules=[("calculate", "calculator"), ("help", "support")])
        self.assertEqual(router.route("help me calculate").chosen_rule, "calculate")


class AdapterTests(unittest.TestCase):
    """The detector is a replaceable callable; failures must not crash routing."""

    def test_local_adapter_is_deterministic(self):
        self.assertEqual(keyword_detector("Help me CALCULATE"), ["help", "calculate"])
        self.assertEqual(keyword_detector("Help me CALCULATE"), keyword_detector("Help me CALCULATE"))

    def test_substituted_detector_is_used(self):
        router = Router(detect=lambda text: ["calculate"])
        self.assertEqual(router.route("anything").handler, "calculator")

    def test_detector_failure_routes_to_fallback_and_is_logged(self):
        def broken(text):
            raise TimeoutError("service did not answer")

        d = Router(detect=broken).route("help")
        self.assertEqual(d.handler, FALLBACK)
        self.assertIn("TimeoutError", d.reason)

    def test_detector_returns_unknown_intent(self):
        d = Router(detect=lambda text: ["weather"]).route("rain?")
        self.assertEqual(d.handler, FALLBACK)
        self.assertEqual(d.detected, ("weather",))


class FailureTests(unittest.TestCase):
    def test_non_string_request_rejected(self):
        with self.assertRaises(TypeError):
            Router().route(None)

    def test_empty_request_falls_back(self):
        self.assertEqual(Router().route("").handler, FALLBACK)

    def test_wrong_expectation_is_detected(self):
        self.assertNotEqual(Router().route("help").handler, "calculator")


if __name__ == "__main__":
    unittest.main()
