import unittest
from example import LocalBrowserFixture, run_baseline, run_refactored


class TestBrowserGuardrails(unittest.TestCase):

    def test_allowed_origin(self):
        fixture = LocalBrowserFixture()
        actions = [{"url": "https://example.invalid/page"}]

        result = run_baseline(actions, fixture)

        self.assertEqual(result, "Accepted")
        self.assertEqual(len(fixture.executed_actions), 1)

    def test_blocked_origin(self):
        fixture = LocalBrowserFixture()
        actions = [{"url": "https://not-allowed.com"}]

        result = run_baseline(actions, fixture)

        self.assertEqual(result, "Rejected: origin not allowed")
        self.assertEqual(len(fixture.executed_actions), 0)

    def test_step_budget(self):
        fixture = LocalBrowserFixture()
        actions = [
            {"url": "https://example.invalid/1"},
            {"url": "https://example.invalid/2"},
            {"url": "https://example.invalid/3"},
            {"url": "https://example.invalid/4"},
        ]

        result = run_baseline(actions, fixture)

        self.assertEqual(result, "Rejected: step budget exceeded")
        self.assertEqual(len(fixture.executed_actions), 0)

    def test_refactored_matches_baseline(self):
        actions = [
            {"url": "https://example.invalid/1"},
            {"url": "https://example.invalid/2"},
        ]

        baseline_fixture = LocalBrowserFixture()
        refactored_fixture = LocalBrowserFixture()

        baseline_result = run_baseline(actions, baseline_fixture)
        refactored_result = run_refactored(actions, refactored_fixture)

        self.assertEqual(baseline_result, refactored_result)
        self.assertEqual(
            baseline_fixture.executed_actions,
            refactored_fixture.executed_actions,
        )

    def test_blocked_origin_matches_baseline(self):
        actions = [{"url": "https://not-allowed.com"}]

        baseline_fixture = LocalBrowserFixture()
        refactored_fixture = LocalBrowserFixture()

        baseline_result = run_baseline(actions, baseline_fixture)
        refactored_result = run_refactored(actions, refactored_fixture)

        self.assertEqual(baseline_result, refactored_result)
        self.assertEqual(
            baseline_fixture.executed_actions,
            refactored_fixture.executed_actions,
        )

    def test_step_budget_matches_baseline(self):
        actions = [
            {"url": "https://example.invalid/1"},
            {"url": "https://example.invalid/2"},
            {"url": "https://example.invalid/3"},
            {"url": "https://example.invalid/4"},
        ]

        baseline_fixture = LocalBrowserFixture()
        refactored_fixture = LocalBrowserFixture()

        baseline_result = run_baseline(actions, baseline_fixture)
        refactored_result = run_refactored(actions, refactored_fixture)

        self.assertEqual(baseline_result, refactored_result)
        self.assertEqual(
            baseline_fixture.executed_actions,
            refactored_fixture.executed_actions,
        )
        
if __name__ == "__main__":
    unittest.main()