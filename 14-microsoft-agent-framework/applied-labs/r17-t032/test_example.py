"""Unit tests for R17-T032 bounded agent loop (SIMULATION / MOCK)."""

from __future__ import annotations

from collections.abc import Iterator
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import example  # noqa: E402


class BoundedAgentLoopTests(unittest.TestCase):
    def test_normal_plan_stops_within_budget(self) -> None:
        tools, call_log = example.make_recording_tools()
        result = example.run_agent(["inspect", "answer", "stop"], tools)
        expected = example.EXPECTED_RESULTS["normal"]

        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["steps"], 3)
        self.assertEqual(result["trace"], expected["trace"])
        self.assertEqual(result["tool_calls"], expected["tool_calls"])
        self.assertEqual(call_log, expected["tool_calls"])
        self.assertEqual(result, expected)

    def test_endless_plan_stops_at_budget_without_extra_pull(self) -> None:
        pulls = 0

        def endless_gen() -> Iterator[str]:
            nonlocal pulls
            while True:
                pulls += 1
                yield "inspect"

        tools, call_log = example.make_recording_tools()
        result = example.run_agent(endless_gen(), tools, max_steps=example.MAX_STEPS)

        self.assertEqual(result["status"], "budget_exceeded")
        self.assertEqual(result["steps"], example.MAX_STEPS)
        self.assertEqual(pulls, example.MAX_STEPS)
        self.assertEqual(result, example.EXPECTED_RESULTS["endless"])
        self.assertEqual(call_log, example.EXPECTED_RESULTS["endless"]["tool_calls"])

    def test_no_tool_called_after_stop(self) -> None:
        tools, call_log = example.make_recording_tools()
        result = example.run_agent(["stop", "inspect"], tools)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["steps"], 1)
        self.assertEqual(result["trace"], ["stop"])
        self.assertEqual(result["tool_calls"], [])
        self.assertEqual(call_log, [])

        tools2, call_log2 = example.make_recording_tools()
        result2 = example.run_agent(["inspect", "stop", "answer"], tools2)
        self.assertEqual(result2["status"], "stopped")
        self.assertEqual(result2["steps"], 2)
        self.assertEqual(result2["trace"], ["inspect", "stop"])
        self.assertEqual(result2["tool_calls"], ["inspect"])
        self.assertEqual(call_log2, ["inspect"])

    def test_direct_implementation_matches_expected_table_for_all_fixtures(self) -> None:
        self.assertEqual(set(example.FIXTURE_PLANS.keys()), set(example.EXPECTED_RESULTS.keys()))
        for name, plan_factory in example.FIXTURE_PLANS.items():
            with self.subTest(fixture=name):
                tools, call_log = example.make_recording_tools()
                actual = example.run_agent(plan_factory(), tools, max_steps=example.MAX_STEPS)
                expected = example.EXPECTED_RESULTS[name]
                self.assertEqual(actual, expected)
                self.assertEqual(call_log, expected["tool_calls"])

    def test_comparison_catches_deliberate_off_by_one_and_post_stop_bugs(self) -> None:
        # Deliberate bug 1: max_steps off by one (max_steps + 1) on endless plan.
        tools_off_by_one, _ = example.make_recording_tools()
        broken_budget_result = example.run_agent(
            example.FIXTURE_PLANS["endless"](),
            tools_off_by_one,
            max_steps=example.MAX_STEPS + 1,
        )
        self.assertNotEqual(broken_budget_result, example.EXPECTED_RESULTS["endless"])

        # Deliberate bug 2: variant that calls a tool even on/after stop.
        def broken_run_agent_calls_after_stop(plan: list[str]) -> dict[str, object]:
            tools, _ = example.make_recording_tools()
            res = example.run_agent(plan, tools, max_steps=example.MAX_STEPS)
            # Simulate a bug that executes the remaining action after stop.
            if "inspect" in plan and "inspect" not in res["tool_calls"]:
                tools["inspect"]()
                res["tool_calls"].append("inspect")
            return res

        broken_stop_result = broken_run_agent_calls_after_stop(["stop", "inspect", "answer"])
        self.assertNotEqual(broken_stop_result, example.EXPECTED_RESULTS["stop_early"])


if __name__ == "__main__":
    unittest.main()
