import os
import subprocess
import sys
import unittest

from example import CycleError, PlanError, UnknownDependencyError, validate_plan

HERE = os.path.dirname(os.path.abspath(__file__))

# (plan, expected order)
ORDER_TABLE = [
    ({"A": [], "B": ["A"], "C": ["B"]}, ["A", "B", "C"]),
    ({"C": ["B"], "B": ["A"], "A": []}, ["A", "B", "C"]),          # input order must not matter
    ({"A": [], "B": [], "C": ["A", "B"]}, ["A", "B", "C"]),         # alphabetical tie-break
    ({"B": [], "A": []}, ["A", "B"]),
    ({}, []),                                                       # boundary: empty plan
    ({"A": ["B", "B"], "B": []}, ["B", "A"]),                       # duplicate dependency ids
]

# Used only to prove that a deliberately wrong expectation makes the suite fail.
if os.environ.get("R17_T054_BREAK") == "1":
    ORDER_TABLE[0] = (ORDER_TABLE[0][0], ["A", "C", "B"])


class TestPlan(unittest.TestCase):
    def test_order_table(self):
        for plan, expected in ORDER_TABLE:
            with self.subTest(plan=plan):
                self.assertEqual(validate_plan(plan), expected)

    def test_order_respects_dependencies(self):
        plan = {"deploy": ["build", "test"], "test": ["build"], "build": []}
        order = validate_plan(plan)
        for task, deps in plan.items():
            for d in deps:
                self.assertLess(order.index(d), order.index(task))

    def test_cycle_rejected(self):
        with self.assertRaises(CycleError) as cm:
            validate_plan({"A": ["B"], "B": ["A"]})
        self.assertEqual(cm.exception.cycle, ["A", "B", "A"])

    def test_self_dependency_is_cycle(self):
        with self.assertRaises(CycleError):
            validate_plan({"A": ["A"]})

    def test_unknown_dependency_reported_by_task_id(self):
        with self.assertRaises(UnknownDependencyError) as cm:
            validate_plan({"A": [], "B": ["Z"]})
        self.assertEqual(cm.exception.missing, [("B", "Z")])
        self.assertIn("B -> Z", str(cm.exception))

    def test_bad_input_type(self):
        for bad in (None, [], "A"):
            with self.subTest(bad=bad):
                with self.assertRaises(TypeError):
                    validate_plan(bad)


class TestAppliedQuestions(unittest.TestCase):
    """Three applied questions, each with a rationale and an executable check."""

    def test_q1_predict_output(self):
        # Q1 (predict an output): For {"C": ["A","B"], "B": [], "A": []}, what order is returned?
        # Answer: ["A", "B", "C"].
        # Rationale: A and B have no dependencies, so both are ready at once. The tie-break picks
        # the alphabetically smallest ID first, so A then B. C only becomes ready after both finish.
        self.assertEqual(validate_plan({"C": ["A", "B"], "B": [], "A": []}), ["A", "B", "C"])

    def test_q2_diagnose_failure(self):
        # Q2 (diagnose a failure): validate_plan({"A": ["B"], "B": ["C"], "C": ["A"]}) fails. Why?
        # Answer: CycleError with the path A -> B -> C -> A.
        # Rationale: every task has an unfinished dependency, so none is ever ready and the
        # ordering stalls; the leftover tasks form a cycle, which the function then reports.
        with self.assertRaises(CycleError) as cm:
            validate_plan({"A": ["B"], "B": ["C"], "C": ["A"]})
        self.assertEqual(cm.exception.cycle, ["A", "B", "C", "A"])

    def test_q3_boundary_policy(self):
        # Q3 (choose a boundary policy): a plan has a typo'd dependency AND a cycle.
        # Which error should win? Chosen policy: unknown dependency is reported first.
        # Rationale: a missing task makes the graph itself incomplete, so a cycle search over
        # it would be unreliable; fix the plan's contents first, then check its structure.
        plan = {"A": ["B"], "B": ["A"], "C": ["Z"]}
        with self.assertRaises(UnknownDependencyError):
            validate_plan(plan)
        # Policy is deliberate: the same plan without the typo is then reported as a cycle.
        with self.assertRaises(CycleError):
            validate_plan({"A": ["B"], "B": ["A"], "C": []})


@unittest.skipIf(os.environ.get("R17_T054_BREAK") == "1", "meta-test: avoid recursion")
class TestDeliberateFailure(unittest.TestCase):
    def test_wrong_expected_result_fails_suite(self):
        env = dict(os.environ, R17_T054_BREAK="1")
        proc = subprocess.run([sys.executable, "-m", "unittest", "test_example.TestPlan"],
                              cwd=HERE, env=env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()