"""Automated unit tests for the R17-T059 routing evaluation lab."""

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


class TestRoutingEvaluation(unittest.TestCase):
    """Tests for routing rules, audit records, edge cases, and 3-config eval."""

    def test_help_routes_to_support_with_audit_record_and_log(self) -> None:
        with self.assertLogs("r17_t059.router", level="INFO") as logs:
            rec = example.route_request("I need help resetting my password.")

        self.assertEqual(rec["config_name"], "strict_priority")
        self.assertEqual(rec["matched_intents"], ["support"])
        self.assertEqual(rec["matched_rules"], ["help->support"])
        self.assertEqual(rec["selected_rule"], "help->support")
        self.assertEqual(rec["selected_handler"], "support")
        self.assertEqual(rec["priority"], 1)
        self.assertFalse(rec["ambiguous"])
        self.assertTrue(rec["simulated"])
        self.assertIn("[SIMULATED support handler]", rec["simulated_response"])
        self.assertIn("Matched whole-word keyword 'help'", rec["reason"])
        self.assertIn("rule=help->support", logs.output[0])

    def test_calculate_routes_to_calculator(self) -> None:
        with self.assertLogs("r17_t059.router", level="INFO") as logs:
            rec = example.route_request("Please calculate 25 * 4.")

        self.assertEqual(rec["matched_intents"], ["calculator"])
        self.assertEqual(rec["matched_rules"], ["calculate->calculator"])
        self.assertEqual(rec["selected_rule"], "calculate->calculator")
        self.assertEqual(rec["selected_handler"], "calculator")
        self.assertEqual(rec["priority"], 2)
        self.assertFalse(rec["ambiguous"])
        self.assertIn("[SIMULATED calculator handler]", rec["simulated_response"])
        self.assertIn("rule=calculate->calculator", logs.output[0])

    def test_unknown_intent_routes_to_fallback(self) -> None:
        with self.assertLogs("r17_t059.router", level="INFO") as logs:
            rec = example.route_request("What is the weather forecast today?")

        self.assertEqual(rec["matched_intents"], [])
        self.assertEqual(rec["matched_rules"], [])
        self.assertEqual(rec["selected_rule"], "default->fallback")
        self.assertEqual(rec["selected_handler"], "fallback")
        self.assertEqual(rec["priority"], 99)
        self.assertFalse(rec["ambiguous"])
        self.assertIn("[SIMULATED fallback handler]", rec["simulated_response"])
        self.assertIn("rule=default->fallback", logs.output[0])

    def test_case_insensitive_matching(self) -> None:
        with self.assertLogs("r17_t059.router", level="INFO"):
            rec_help = example.route_request("HELP! My account is locked.")
            rec_calc = example.route_request("CALCULATE the tax on 100.")
        self.assertEqual(rec_help["selected_handler"], "support")
        self.assertEqual(rec_calc["selected_handler"], "calculator")

    def test_whole_word_boundaries_reject_substrings(self) -> None:
        boundary_non_matches = [
            "That guide was helpful, thank you.",
            "We may recalculate using a calculator later.",
            "helpers precalculated the result",
            "help123 or my_help",
        ]
        for text in boundary_non_matches:
            with self.subTest(text=text):
                with self.assertLogs("r17_t059.router", level="INFO"):
                    rec = example.route_request(text)
                self.assertEqual(rec["selected_handler"], "fallback")
                self.assertEqual(rec["matched_rules"], [])

        with self.assertLogs("r17_t059.router", level="INFO"):
            punct_help = example.route_request("help!")
            punct_calc = example.route_request("(calculate)")
        self.assertEqual(punct_help["selected_handler"], "support")
        self.assertEqual(punct_calc["selected_handler"], "calculator")

    def test_ambiguous_request_and_documented_priority_order_independent(self) -> None:
        help_first = "Can you help me calculate the travel cost?"
        calc_first = "Calculate the travel cost and help me review it."

        with self.assertLogs("r17_t059.router", level="INFO"):
            rec_a = example.route_request(help_first)
            rec_b = example.route_request(calc_first)

        for rec in (rec_a, rec_b):
            self.assertTrue(rec["ambiguous"])
            self.assertEqual(rec["matched_intents"], ["support", "calculator"])
            self.assertEqual(
                rec["matched_rules"], ["help->support", "calculate->calculator"]
            )
            self.assertEqual(rec["selected_rule"], "help->support")
            self.assertEqual(rec["selected_handler"], "support")
            self.assertEqual(rec["priority"], 1)
            self.assertIn("priority rule support (1) > calculator (2)", rec["reason"])

        self.assertEqual(rec_a["selected_handler"], rec_b["selected_handler"])
        self.assertEqual(rec_a["priority"], rec_b["priority"])

    def test_empty_and_malformed_inputs(self) -> None:
        for empty_text in ("", "   ", "   \n\t"):
            with self.subTest(empty_text=repr(empty_text)):
                with self.assertLogs("r17_t059.router", level="INFO"):
                    rec = example.route_request(empty_text)
                self.assertEqual(rec["selected_rule"], "empty_input->fallback")
                self.assertEqual(rec["selected_handler"], "fallback")
                self.assertEqual(rec["priority"], 99)
                self.assertFalse(rec["ambiguous"])

        for bad_input in (None, 42, ["help"], {"input": "help"}):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(TypeError):
                    example.route_request(bad_input)  # type: ignore[arg-type]

        bad_cfg = example.RouterConfig(
            name="bad",
            description="invalid policy",
            support_keywords=("help",),
            calculator_keywords=("calculate",),
            ambiguity_policy="random",
        )
        with self.assertRaises(ValueError):
            example.route_request("help", config=bad_cfg)

    def test_three_controlled_configurations_evaluation(self) -> None:
        null_logger = logging.getLogger("r17_t059.test_silent")
        null_logger.addHandler(logging.NullHandler())
        null_logger.propagate = False

        experiment = example.run_experiment(logger=null_logger)
        self.assertEqual(experiment["dataset_size"], 13)
        self.assertEqual(experiment["configurations_compared"], 3)

        by_name = {r["config_name"]: r for r in experiment["results"]}

        # Config 1: strict_fallback_on_ambiguity (9/13 correct; ambiguous -> fallback)
        c1 = by_name["strict_fallback_on_ambiguity"]
        self.assertEqual(c1["correct_count"], 9)
        self.assertEqual(c1["incorrect_count"], 4)
        self.assertEqual(c1["ambiguous_count"], 2)
        self.assertEqual(c1["ambiguous_resolved_to_support"], 0)
        self.assertEqual(c1["fallback_count"], 9)

        # Config 2: strict_priority (11/13 correct; resolves ambiguity via priority)
        c2 = by_name["strict_priority"]
        self.assertEqual(c2["correct_count"], 11)
        self.assertEqual(c2["incorrect_count"], 2)
        self.assertEqual(c2["ambiguous_count"], 2)
        self.assertEqual(c2["ambiguous_resolved_to_support"], 2)
        self.assertEqual(c2["fallback_count"], 7)

        # Config 3: expanded_priority (12/13 correct; catches paraphrases, hits polysemy false positive)
        c3 = by_name["expanded_priority"]
        self.assertEqual(c3["correct_count"], 12)
        self.assertEqual(c3["incorrect_count"], 1)
        self.assertEqual(c3["ambiguous_count"], 2)
        self.assertEqual(c3["ambiguous_resolved_to_support"], 2)
        self.assertEqual(c3["fallback_count"], 4)

        c3_cases = {c["id"]: c for c in c3["cases"]}
        self.assertTrue(c3_cases["paraphrase_assist"]["correct"])
        self.assertTrue(c3_cases["paraphrase_compute"]["correct"])
        self.assertFalse(c3_cases["false_positive_polysemy"]["correct"])
        self.assertEqual(c3_cases["false_positive_polysemy"]["actual_handler"], "support")

    def test_cli_single_input_experiment_and_invalid_flag(self) -> None:
        root_logger = logging.getLogger()
        orig_handlers = list(root_logger.handlers)
        orig_level = root_logger.level
        try:
            stdout_single = io.StringIO()
            stderr_single = io.StringIO()
            with (
                contextlib.redirect_stdout(stdout_single),
                contextlib.redirect_stderr(stderr_single),
            ):
                code_single = example.main(["--input", "help me calculate 2+2"])
            self.assertEqual(code_single, 0)
            payload_single = json.loads(stdout_single.getvalue())
            self.assertEqual(payload_single["selected_handler"], "support")
            self.assertTrue(payload_single["ambiguous"])
            self.assertIn("rule=help->support", stderr_single.getvalue())

            stdout_exp = io.StringIO()
            stderr_exp = io.StringIO()
            with (
                contextlib.redirect_stdout(stdout_exp),
                contextlib.redirect_stderr(stderr_exp),
            ):
                code_exp = example.main([])
            self.assertEqual(code_exp, 0)
            exp_payload = json.loads(stdout_exp.getvalue())
            self.assertEqual(exp_payload["configurations_compared"], 3)

            err_bad = io.StringIO()
            with contextlib.redirect_stderr(err_bad):
                with self.assertRaises(SystemExit) as exit_ctx:
                    example.main(["--config", "unknown_cfg"])
            self.assertNotEqual(exit_ctx.exception.code, 0)
        finally:
            root_logger.handlers[:] = orig_handlers
            root_logger.setLevel(orig_level)


if __name__ == "__main__":
    unittest.main()
