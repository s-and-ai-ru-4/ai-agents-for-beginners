import os
import subprocess
import sys
import unittest

import example

HERE = os.path.dirname(os.path.abspath(__file__))

# (input, expected handler, expected chosen rule, expected handler output)
EXPECTED = [
    ("I need help",              "support",    "help_keyword",      "support: ticket opened for 'I need help'"),
    ("HELP",                     "support",    "help_keyword",      "support: ticket opened for 'HELP'"),
    ("calculate 2 + 3",          "calculator", "calculate_keyword", "calculator: 5"),
    ("2+3",                      "calculator", "calculate_keyword", "calculator: 5"),
    ("what is the weather",      "fallback",   "fallback_default",  "fallback: sorry, I can't handle that request"),
    ("help me calculate 2 + 3",  "support",    "help_keyword",      "support: ticket opened for 'help me calculate 2 + 3'"),
    ("",                         "fallback",   "fallback_default",  "fallback: sorry, I can't handle that request"),
    ("helpful tips",             "fallback",   "fallback_default",  "fallback: sorry, I can't handle that request"),
    ("calculate 10 / 0",         "calculator", "calculate_keyword", "calculator: error: division by zero"),
    ("calculate something",      "calculator", "calculate_keyword", "calculator: error: no arithmetic expression found"),
]

# Used only to prove that a deliberately wrong expectation makes the suite fail.
if os.environ.get("R17_T052_BREAK") == "1":
    EXPECTED[2] = ("calculate 2 + 3", "calculator", "calculate_keyword", "calculator: 6")


def reference_route(text):
    """Simpler, independent approach: plain string handling, no regex or Rule objects."""
    cleaned = "".join(c if c.isalpha() else " " for c in text.lower()).split()
    if any(w in cleaned for w in ("help", "support", "assist")):
        return "support"
    has_digits_op = any(op in text for op in "+-*/") and any(c.isdigit() for c in text)
    if has_digits_op or any(w in cleaned for w in ("calculate", "compute", "sum", "add", "multiply")):
        return "calculator"
    return "fallback"


class TestRouting(unittest.TestCase):
    def test_expected_table(self):
        for text, handler, rule, output in EXPECTED:
            with self.subTest(text=text):
                decision, actual = example.handle(text)
                self.assertEqual(decision.handler, handler)
                self.assertEqual(decision.chosen_rule, rule)
                self.assertEqual(actual, output)

    def test_direct_matches_independent_reference(self):
        for text, *_ in EXPECTED:
            with self.subTest(text=text):
                self.assertEqual(example.route(text).handler, reference_route(text))

    def test_ambiguity_logs_chosen_rule(self):
        log = []
        example.route("help me calculate 2 + 3", log)
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["matched_rules"], ("help_keyword", "calculate_keyword"))
        self.assertEqual(log[0]["chosen_rule"], "help_keyword")

    def test_failure_non_string_input(self):
        for bad in (None, 42, ["help"]):
            with self.subTest(bad=bad):
                with self.assertRaises(TypeError):
                    example.route(bad)


@unittest.skipIf(os.environ.get("R17_T052_BREAK") == "1", "meta-test: avoid recursion")
class TestDeliberateFailure(unittest.TestCase):
    def test_wrong_expected_result_fails_suite(self):
        env = dict(os.environ, R17_T052_BREAK="1")
        proc = subprocess.run([sys.executable, "-m", "unittest", "test_example.TestRouting"],
                              cwd=HERE, env=env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()