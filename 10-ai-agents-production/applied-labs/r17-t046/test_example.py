import unittest
from example import analyze_events, events


class TestTraceAnalyzer(unittest.TestCase):

    def test_all_requests(self):
        result = analyze_events(events)

        expected = [
            {
                "request_id": "A",
                "duration_ms": 12,
                "tool_calls": 2,
                "status": "success"
            },
            {
                "request_id": "B",
                "duration_ms": 7,
                "tool_calls": 1,
                "status": "failed"
            },
            {
                "request_id": "C",
                "duration_ms": None,
                "tool_calls": 1,
                "status": "incomplete"
            }
        ]

        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()