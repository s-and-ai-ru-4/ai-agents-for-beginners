"""Automated unit tests for the R17-T056 deterministic routing lab."""

from __future__ import annotations

import contextlib
import io
import json
import logging
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parent
if str(_LAB_DIR) not in sys.path:
    sys.path.insert(0, str(_LAB_DIR))

import example  # noqa: E402


class TestAgentComponentRouting(unittest.TestCase):
    """Tests covering the routing contract, boundaries, failures, and refactor."""

    def test_help_routing(self) -> None:
        cases = [
            "I need help resetting my workspace configuration.",
            "HELP! My deployment failed.",
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertLogs("r17_t056.router", level="INFO") as logs:
                    record = example.route_request(text)

                self.assertEqual(record["input"], text)
                self.assertEqual(record["matched_intents"], ["help"])
                self.assertEqual(record["matched_rules"], ["help->support"])
                self.assertEqual(record["selected_rule"], "help->support")
                self.assertEqual(record["selected_handler"], "support")
                self.assertEqual(record["priority"], 1)
                self.assertFalse(record["ambiguous"])
                self.assertTrue(record["simulated"])
                self.assertIn("[SIMULATED support handler]", record["simulated_response"])
                self.assertIn("rule=help->support", logs.output[0])

    def test_calculate_routing(self) -> None:
        cases = [
            "Please calculate the monthly total for 3 seats.",
            "Can we CALCULATE, then save?",
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertLogs("r17_t056.router", level="INFO") as logs:
                    record = example.route_request(text)

                self.assertEqual(record["matched_intents"], ["calculate"])
                self.assertEqual(record["matched_rules"], ["calculate->calculator"])
                self.assertEqual(record["selected_rule"], "calculate->calculator")
                self.assertEqual(record["selected_handler"], "calculator")
                self.assertEqual(record["priority"], 2)
                self.assertFalse(record["ambiguous"])
                self.assertIn(
                    "[SIMULATED calculator handler]", record["simulated_response"]
                )
                self.assertIn("rule=calculate->calculator", logs.output[0])

    def test_unknown_fallback_routing(self) -> None:
        with self.assertLogs("r17_t056.router", level="INFO") as logs:
            record = example.route_request("What is the weather forecast for tomorrow?")

        self.assertEqual(record["matched_intents"], [])
        self.assertEqual(record["matched_rules"], [])
        self.assertEqual(record["selected_rule"], "default->fallback")
        self.assertEqual(record["selected_handler"], "fallback")
        self.assertEqual(record["priority"], 99)
        self.assertFalse(record["ambiguous"])
        self.assertIn("[SIMULATED fallback handler]", record["simulated_response"])
        self.assertIn("rule=default->fallback", logs.output[0])

    def test_ambiguous_input_and_priority_independent_of_keyword_order(self) -> None:
        help_first = "Can you help me calculate the travel budget?"
        calculate_first = "Calculate the travel budget and help me check it."

        with self.assertLogs("r17_t056.router", level="INFO") as logs_a:
            rec_a = example.route_request(help_first)
        with self.assertLogs("r17_t056.router", level="INFO") as logs_b:
            rec_b = example.route_request(calculate_first)

        for rec, logs in ((rec_a, logs_a), (rec_b, logs_b)):
            self.assertTrue(rec["ambiguous"])
            self.assertEqual(rec["matched_intents"], ["help", "calculate"])
            self.assertEqual(
                rec["matched_rules"], ["help->support", "calculate->calculator"]
            )
            self.assertEqual(rec["selected_rule"], "help->support")
            self.assertEqual(rec["selected_handler"], "support")
            self.assertEqual(rec["priority"], 1)
            self.assertEqual(rec["priority_policy"], example.PRIORITY_POLICY)
            self.assertIn("Ambiguous input", rec["reason"])
            self.assertIn("matched=help->support,calculate->calculator", logs.output[0])

        # Priority decision fields must match identically regardless of keyword order.
        self.assertEqual(rec_a["selected_handler"], rec_b["selected_handler"])
        self.assertEqual(rec_a["selected_rule"], rec_b["selected_rule"])
        self.assertEqual(rec_a["matched_intents"], rec_b["matched_intents"])
        self.assertEqual(rec_a["priority"], rec_b["priority"])
        self.assertEqual(rec_a["reason"], rec_b["reason"])

    def test_empty_and_whitespace_boundary_inputs(self) -> None:
        for text in ("", "   ", "\t\n  "):
            with self.subTest(text=repr(text)):
                with self.assertLogs("r17_t056.router", level="INFO") as logs:
                    record = example.route_request(text)

                self.assertEqual(record["normalized_input"], "")
                self.assertEqual(record["matched_intents"], [])
                self.assertEqual(record["selected_rule"], "default->fallback")
                self.assertEqual(record["selected_handler"], "fallback")
                self.assertEqual(record["priority"], 99)
                self.assertFalse(record["ambiguous"])
                self.assertIn("empty or whitespace-only", record["reason"])
                self.assertIn("<empty>", record["simulated_response"])
                self.assertIn("rule=default->fallback", logs.output[0])

    def test_whole_word_keyword_boundaries(self) -> None:
        non_matching_inputs = [
            "That documentation was helpful, thanks!",
            "Let us recalculate the estimate with a calculator.",
            "My helper script precalculated the score.",
            "help123 is not a separate word.",
            "Need my_help now.",
        ]
        for text in non_matching_inputs:
            with self.subTest(non_match=text):
                decision = example.resolve_routing_rule(text)
                self.assertEqual(decision.matched_intents, [])
                self.assertEqual(decision.selected_handler, "fallback")

        matching_punctuation_inputs = [
            ("help!", "support"),
            ("(calculate)", "calculator"),
            ("help,calculate", "support"),
        ]
        for text, expected_handler in matching_punctuation_inputs:
            with self.subTest(punctuation_match=text):
                decision = example.resolve_routing_rule(text)
                self.assertEqual(decision.selected_handler, expected_handler)

    def test_extracted_component_has_single_responsibility(self) -> None:
        with self.assertNoLogs("r17_t056.router", level="INFO"):
            decision = example.resolve_routing_rule("Please help me")

        self.assertEqual(decision.selected_handler, "support")
        self.assertEqual(decision.selected_rule, "help->support")
        self.assertEqual(decision.priority, 1)

    def test_failure_cases_invalid_types_and_cli_arguments(self) -> None:
        for bad_input in (None, 123, ["help"]):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(TypeError):
                    example.resolve_routing_rule(bad_input)  # type: ignore[arg-type]
                with self.assertRaises(TypeError):
                    example.route_request(bad_input)  # type: ignore[arg-type]
                with self.assertRaises(TypeError):
                    example.route_request_baseline(bad_input)  # type: ignore[arg-type]

        stderr_buffer = io.StringIO()
        with contextlib.redirect_stderr(stderr_buffer):
            with self.assertRaises(SystemExit) as exit_ctx:
                example.main(["--mode", "invalid"])
        self.assertNotEqual(exit_ctx.exception.code, 0)

    def test_cli_single_input_and_compare_mode(self) -> None:
        root_logger = logging.getLogger()
        original_handlers = list(root_logger.handlers)
        original_level = root_logger.level
        stdout_buffer = io.StringIO()
        stderr_buffer = io.StringIO()
        try:
            with (
                contextlib.redirect_stdout(stdout_buffer),
                contextlib.redirect_stderr(stderr_buffer),
            ):
                exit_code = example.main(["--input", "help me"])
        finally:
            root_logger.handlers[:] = original_handlers
            root_logger.setLevel(original_level)

        self.assertEqual(exit_code, 0)
        payload = json.loads(stdout_buffer.getvalue())
        self.assertEqual(payload["selected_handler"], "support")
        self.assertIn("rule=help->support", stderr_buffer.getvalue())

        compare_buffer = io.StringIO()
        with contextlib.redirect_stdout(compare_buffer):
            compare_exit = example.main(["--mode", "compare"])
        self.assertEqual(compare_exit, 0)
        compare_payload = json.loads(compare_buffer.getvalue())
        self.assertTrue(compare_payload["all_equivalent"])
        self.assertEqual(compare_payload["total_cases"], len(example.DEFAULT_FIXTURES))

    def test_baseline_and_refactored_equivalence(self) -> None:
        extra_cases = [
            {"id": "extra_empty", "input": ""},
            {"id": "extra_punct_ambiguous", "input": "calculate! and help?"},
            {"id": "extra_upper_calc", "input": "CALCULATE TAX"},
            {"id": "extra_helpful", "input": "helpful guide"},
        ]
        all_cases = example.DEFAULT_FIXTURES + extra_cases
        comparison = example.compare_baseline_and_refactored(all_cases)

        self.assertEqual(comparison["total_cases"], len(all_cases))
        self.assertTrue(comparison["all_records_equal"])
        self.assertTrue(comparison["all_logs_equal"])
        self.assertTrue(comparison["all_equivalent"])

        for case in all_cases:
            with self.subTest(case_id=case["id"]):
                with self.assertLogs("r17_t056.router", level="INFO") as base_logs:
                    base_record = example.route_request_baseline(case["input"])
                with self.assertLogs("r17_t056.router", level="INFO") as ref_logs:
                    ref_record = example.route_request(case["input"])

                self.assertEqual(base_record, ref_record)
                self.assertEqual(base_logs.output, ref_logs.output)


if __name__ == "__main__":
    unittest.main()
