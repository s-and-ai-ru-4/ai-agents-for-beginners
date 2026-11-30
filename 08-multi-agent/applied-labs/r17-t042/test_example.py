"""Checks for R17-T042. Run from the repository root:

    python3 -m unittest discover -s 08-multi-agent/applied-labs/r17-t042 -p "test_*.py"
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from example import (  # noqa: E402
    EXPECTED,
    CycleError,
    UnknownDependencyError,
    order_plan,
    order_plan_reference,
    run,
)


class ContractTests(unittest.TestCase):
    """The three cases named in the task."""

    def test_linear_plan_orders_a_b_c(self):
        self.assertEqual(order_plan({"A": [], "B": ["A"], "C": ["B"]}), ["A", "B", "C"])

    def test_cycle_a_b_a_is_rejected(self):
        with self.assertRaises(CycleError) as ctx:
            order_plan({"A": ["B"], "B": ["A"]})
        self.assertEqual(ctx.exception.tasks, ["A", "B"])

    def test_unknown_dependency_reported_by_task_id(self):
        with self.assertRaises(UnknownDependencyError) as ctx:
            order_plan({"A": [], "B": ["A", "Z"]})
        self.assertEqual(ctx.exception.missing, {"B": ["Z"]})
        self.assertIn("'B'", str(ctx.exception))


class BoundaryTests(unittest.TestCase):
    def test_empty_plan(self):
        self.assertEqual(order_plan({}), [])

    def test_self_dependency_is_a_cycle(self):
        with self.assertRaises(CycleError):
            order_plan({"A": ["A"]})

    def test_duplicate_dependency_counted_once(self):
        self.assertEqual(order_plan({"A": [], "B": ["A", "A"]}), ["A", "B"])

    def test_unknown_checked_before_cycle(self):
        # Both problems present: the unknown ID is reported first.
        with self.assertRaises(UnknownDependencyError):
            order_plan({"A": ["B"], "B": ["A", "Z"]})


class ComparisonTests(unittest.TestCase):
    """Direct implementation vs independent reference vs explicit table."""

    def test_every_fixture_agrees(self):
        for row in EXPECTED:
            with self.subTest(case=row["name"]):
                self.assertEqual(run(order_plan, row["plan"]), row["expect"])
                self.assertEqual(run(order_plan_reference, row["plan"]), row["expect"])

    def test_order_respects_every_dependency(self):
        for row in EXPECTED:
            if not isinstance(row["expect"], list):
                continue
            order = order_plan(row["plan"])
            position = {task: i for i, task in enumerate(order)}
            for task, deps in row["plan"].items():
                for dep in deps:
                    self.assertLess(position[dep], position[task], row["name"])

    def test_wrong_expectation_is_detected(self):
        # A deliberately wrong expected result must not match.
        self.assertNotEqual(order_plan({"A": [], "B": ["A"], "C": ["B"]}), ["C", "B", "A"])


if __name__ == "__main__":
    unittest.main()
