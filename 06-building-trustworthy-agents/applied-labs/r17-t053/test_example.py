import os
import subprocess
import sys
import unittest

import example
from example import StubExecutor, run_policy, validate

HERE = os.path.dirname(os.path.abspath(__file__))

# (action, expected decision, expected reason)
EXPECTED = [
    ({"tool": "read", "args": {"path": "notes/a.txt"}}, "allowed", "ok"),
    ({"tool": "delete", "args": {"path": "notes/a.txt"}}, "rejected", "tool_not_allowed:delete"),
    ({"tool": "read", "args": {}}, "rejected", "missing_required_arg:path"),
    ({"tool": "read", "args": {"path": 5}}, "rejected", "bad_type:path"),
    ({"tool": "read", "args": {"path": "../secret"}}, "rejected", "invalid_path"),
    ({"tool": "read", "args": {"path": ""}}, "rejected", "invalid_path"),
    ({"tool": "list", "args": {"path": "docs", "limit": 3}}, "allowed", "ok"),
    ({"tool": "read", "args": {"path": "a", "extra": 1}}, "rejected", "unexpected_arg:extra"),
    ({}, "rejected", "tool_not_allowed:None"),
]

# Used only to prove that a deliberately wrong expectation makes the suite fail.
if os.environ.get("R17_T053_BREAK") == "1":
    EXPECTED[1] = (EXPECTED[1][0], "allowed", "ok")


class TestPolicy(unittest.TestCase):
    def test_expected_table(self):
        for action, decision, reason in EXPECTED:
            with self.subTest(action=action):
                ok, actual_reason = validate(action)
                self.assertEqual("allowed" if ok else "rejected", decision)
                self.assertEqual(actual_reason, reason)

    def test_fixture_outcomes(self):
        ex = StubExecutor()
        res = run_policy(example.FIXTURE, ex)
        self.assertEqual([t["decision"] for t in res.trace], ["allowed", "rejected", "rejected"])
        self.assertEqual(res.outputs, ["stub:read:notes/a.txt"])

    def test_rejected_never_reach_executor(self):
        ex = StubExecutor()
        res = run_policy(example.FIXTURE, ex)
        rejected_actions = [a for a, _ in res.rejected]
        self.assertEqual(len(ex.calls), 1)
        for a in rejected_actions:
            self.assertNotIn(a, ex.calls)

    def test_invariant_trace_determines_output(self):
        ex = StubExecutor()
        actions = [a for a, _, _ in EXPECTED]
        res = run_policy(actions, ex)
        allowed_from_trace = [t["action"] for t in res.trace if t["decision"] == "allowed"]
        self.assertEqual(res.executed, allowed_from_trace)
        self.assertEqual(ex.calls, allowed_from_trace)
        self.assertEqual(len(res.executed) + len(res.rejected), len(actions))
        self.assertEqual(len(res.outputs), len(allowed_from_trace))

    def test_state_trace_counters_monotonic(self):
        res = run_policy([a for a, _, _ in EXPECTED], StubExecutor())
        for i, t in enumerate(res.trace, start=1):
            self.assertEqual(t["step"], i)
            self.assertEqual(t["executed_so_far"] + t["rejected_so_far"], i)

    def test_empty_input(self):
        ex = StubExecutor()
        res = run_policy([], ex)
        self.assertEqual((res.trace, res.outputs, ex.calls), ([], [], []))


@unittest.skipIf(os.environ.get("R17_T053_BREAK") == "1", "meta-test: avoid recursion")
class TestDeliberateFailure(unittest.TestCase):
    def test_wrong_expected_result_fails_suite(self):
        env = dict(os.environ, R17_T053_BREAK="1")
        proc = subprocess.run([sys.executable, "-m", "unittest", "test_example.TestPolicy"],
                              cwd=HERE, env=env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()