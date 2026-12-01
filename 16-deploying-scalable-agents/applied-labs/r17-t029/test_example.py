"""Unit tests for R17-T029 trace aggregation evaluation experiment."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import example  # noqa: E402


class TraceAggregationTests(unittest.TestCase):
    def test_fixture_contract_metrics_and_incomplete_handling(self) -> None:
        summaries = example.aggregate_traces(example.FIXTURE_TRACES)
        self.assertEqual(
            summaries["A"],
            {
                "request_id": "A",
                "status": "success",
                "complete": True,
                "duration_ms": 12,
                "tool_calls": 2,
            },
        )
        self.assertEqual(
            summaries["B"],
            {
                "request_id": "B",
                "status": "failure",
                "complete": True,
                "duration_ms": 9,
                "tool_calls": 1,
            },
        )
        self.assertEqual(
            summaries["C"],
            {
                "request_id": "C",
                "status": "incomplete",
                "complete": False,
                "duration_ms": None,
                "tool_calls": 1,
            },
        )
        self.assertNotEqual(summaries["C"]["duration_ms"], 0)

    def test_prompt_contents_are_never_included(self) -> None:
        summaries = example.aggregate_traces(example.FIXTURE_TRACES)
        self.assertFalse(example.contains_prompt_leak(summaries))

    def test_three_controlled_sizes_pass_correctness_and_scale_linearly(self) -> None:
        report = example.run_size_experiment()
        self.assertEqual(len(report), 3)
        self.assertEqual([r["requests_aggregated"] for r in report], [3, 30, 300])
        self.assertTrue(all(r["correctness_ok"] for r in report))
        self.assertTrue(all(not r["prompt_leaked"] for r in report))
        self.assertLess(report[0]["operations_count"], report[1]["operations_count"])
        self.assertLess(report[1]["operations_count"], report[2]["operations_count"])

    def test_invalid_trace_records_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            example.aggregate_traces(
                [
                    {"request_id": "X", "event": "start", "timestamp_ms": 50},
                    {"request_id": "X", "event": "end", "timestamp_ms": 40, "status": "success"},
                ]
            )
        with self.assertRaises(ValueError):
            example.aggregate_traces(
                [{"request_id": "Y", "event": "unknown_event", "timestamp_ms": 10}]
            )

    def test_empty_trace_stream_returns_empty_summary(self) -> None:
        self.assertEqual(example.aggregate_traces([]), {})


if __name__ == "__main__":
    unittest.main()
