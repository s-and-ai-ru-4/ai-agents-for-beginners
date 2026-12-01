"""Unit tests for R17-T028 bounded agent loop with failure and recovery."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import example  # noqa: E402


class BoundedAgentRecoveryTests(unittest.TestCase):
    def test_normal_plan_terminates_cleanly(self) -> None:
        tools, call_log = example.make_recording_tools()
        result = example.run_agent(["inspect", "answer", "stop"], tools, max_steps=3)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["steps"], 3)
        self.assertEqual(result["trace"], ["inspect", "answer", "stop"])
        self.assertEqual(result["tool_calls"], ["inspect", "answer"])
        self.assertEqual(call_log, ["inspect", "answer"])

    def test_endless_plan_stops_at_three_steps_without_extra_pull(self) -> None:
        pulled = 0

        def endless_actions():
            nonlocal pulled
            while True:
                pulled += 1
                yield "inspect"

        tools, call_log = example.make_recording_tools()
        result = example.run_agent(endless_actions(), tools, max_steps=3)
        self.assertEqual(result["status"], "budget_exceeded")
        self.assertEqual(result["steps"], 3)
        self.assertEqual(pulled, 3)
        self.assertEqual(result["trace"], ["inspect", "inspect", "inspect"])
        self.assertEqual(call_log, ["inspect", "inspect", "inspect"])

    def test_no_tool_called_after_stop(self) -> None:
        tools, call_log = example.make_recording_tools()
        result = example.run_agent(["stop", "inspect", "answer"], tools, max_steps=3)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["steps"], 1)
        self.assertEqual(result["trace"], ["stop"])
        self.assertEqual(result["tool_calls"], [])
        self.assertEqual(call_log, [])

    def test_missing_empty_and_invalid_inputs_explain_error(self) -> None:
        tools, call_log = example.make_recording_tools()
        with self.assertRaisesRegex(example.AgentInputError, "Missing plan"):
            example.run_agent(None, tools, max_steps=3)
        with self.assertRaisesRegex(example.AgentInputError, "Empty plan"):
            example.run_agent([], tools, max_steps=3)
        with self.assertRaisesRegex(example.AgentInputError, "Invalid action 'delete_db'"):
            example.run_agent(["inspect", "delete_db", "stop"], tools, max_steps=3)
        self.assertEqual(call_log, ["inspect"])

    def test_recovery_on_next_valid_input_after_failures(self) -> None:
        session = example.run_with_recovery(
            [
                ("missing_plan", None),
                ("recovery_1", ["inspect", "answer", "stop"]),
                ("invalid_action", ["inspect", "bad_tool", "stop"]),
                ("recovery_2", ["inspect", "answer", "stop"]),
            ],
            max_steps=3,
        )
        self.assertEqual([entry["status"] for entry in session], ["error", "stopped", "error", "stopped"])
        self.assertIn("Missing plan", session[0]["error"])
        self.assertEqual(session[0]["recorded_tool_log"], [])
        self.assertTrue(session[1]["recovered_after_error"])
        self.assertEqual(session[1]["recorded_tool_log"], ["inspect", "answer"])

        self.assertIn("Invalid action 'bad_tool'", session[2]["error"])
        self.assertEqual(session[2]["recorded_tool_log"], ["inspect"])
        self.assertTrue(session[3]["recovered_after_error"])
        self.assertEqual(session[3]["trace"], ["inspect", "answer", "stop"])


if __name__ == "__main__":
    unittest.main()
