"""Automated unit tests for the R17-T057 dependency-plan validation lab."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parent
if str(_LAB_DIR) not in sys.path:
    sys.path.insert(0, str(_LAB_DIR))

import example  # noqa: E402


class TestDependencyPlanValidation(unittest.TestCase):
    """Tests covering topological ordering, validation errors, boundaries, and CLI."""

    def test_valid_chain_a_b_c(self) -> None:
        result = example.build_execution_plan(example.FIXTURE_PLANS["valid_chain"])
        self.assertTrue(result["valid"])
        self.assertEqual(result["task_count"], 3)
        self.assertEqual(result["execution_order"], ["A", "B", "C"])
        self.assertEqual(result["formatted_order"], "A -> B -> C")
        self.assertEqual(result["dependency_edges"], [["A", "B"], ["B", "C"]])
        self.assertTrue(result["simulated"])

        # Reversing definition order must still produce A -> B -> C.
        reversed_chain = list(reversed(example.FIXTURE_PLANS["valid_chain"]))
        reversed_result = example.build_execution_plan(reversed_chain)
        self.assertEqual(reversed_result["execution_order"], ["A", "B", "C"])

    def test_independent_tasks_are_deterministic(self) -> None:
        result = example.build_execution_plan(example.FIXTURE_PLANS["independent"])
        self.assertTrue(result["valid"])
        self.assertEqual(result["task_count"], 3)
        self.assertEqual(result["execution_order"], ["A", "B", "C"])
        self.assertEqual(result["dependency_edges"], [])

    def test_multiple_dependencies_diamond_and_duplicate_dep_entries(self) -> None:
        diamond_result = example.build_execution_plan(example.FIXTURE_PLANS["diamond"])
        self.assertTrue(diamond_result["valid"])
        self.assertEqual(diamond_result["execution_order"], ["A", "B", "C", "D"])

        # Repeated dependency entry within a single task must not double-count in-degree.
        repeated_dep_plan = [
            {"id": "A", "depends_on": []},
            {"id": "B", "depends_on": ["A", "A"]},
        ]
        repeated_result = example.build_execution_plan(repeated_dep_plan)
        self.assertEqual(repeated_result["execution_order"], ["A", "B"])

    def test_missing_dependency_reports_task_and_missing_id(self) -> None:
        with self.assertRaises(example.PlanValidationError) as ctx:
            example.build_execution_plan(example.FIXTURE_PLANS["missing_dependency"])

        exc = ctx.exception
        self.assertEqual(exc.error_type, "missing_dependency")
        self.assertIn("B", exc.message)
        self.assertIn("X", exc.message)
        self.assertEqual(
            exc.details["missing_dependencies"],
            [{"task_id": "B", "missing_dependency": "X"}],
        )

    def test_missing_dependency_checked_before_cycle_ordering(self) -> None:
        # Even though A <-> B forms a cycle, C's missing dependency X must be reported first.
        plan = [
            {"id": "A", "depends_on": ["B"]},
            {"id": "B", "depends_on": ["A"]},
            {"id": "C", "depends_on": ["X"]},
        ]
        with self.assertRaises(example.PlanValidationError) as ctx:
            example.build_execution_plan(plan)

        self.assertEqual(ctx.exception.error_type, "missing_dependency")
        self.assertIn("C", ctx.exception.message)
        self.assertIn("X", ctx.exception.message)

    def test_cycle_detection_two_node_three_node_and_self_loop(self) -> None:
        with self.assertRaises(example.PlanValidationError) as two_ctx:
            example.build_execution_plan(example.FIXTURE_PLANS["cycle"])
        self.assertEqual(two_ctx.exception.error_type, "cycle_detected")
        self.assertIn("A -> B -> A", two_ctx.exception.message)
        self.assertEqual(two_ctx.exception.details["cycle"], ["A", "B", "A"])

        three_node_cycle = [
            {"id": "A", "depends_on": ["C"]},
            {"id": "B", "depends_on": ["A"]},
            {"id": "C", "depends_on": ["B"]},
        ]
        with self.assertRaises(example.PlanValidationError) as three_ctx:
            example.build_execution_plan(three_node_cycle)
        self.assertEqual(three_ctx.exception.error_type, "cycle_detected")
        self.assertEqual(three_ctx.exception.details["cycle"], ["A", "B", "C", "A"])

        self_loop = [{"id": "A", "depends_on": ["A"]}]
        with self.assertRaises(example.PlanValidationError) as self_ctx:
            example.build_execution_plan(self_loop)
        self.assertEqual(self_ctx.exception.error_type, "cycle_detected")
        self.assertIn("A -> A", self_ctx.exception.message)

    def test_partial_prefix_before_cycle_still_rejects_entire_plan(self) -> None:
        plan = [
            {"id": "Start", "depends_on": []},
            {"id": "X", "depends_on": ["Start", "Y"]},
            {"id": "Y", "depends_on": ["X"]},
        ]
        with self.assertRaises(example.PlanValidationError) as ctx:
            example.build_execution_plan(plan)

        self.assertEqual(ctx.exception.error_type, "cycle_detected")
        self.assertEqual(ctx.exception.details["blocked_tasks"], ["X", "Y"])

    def test_empty_plan_boundary(self) -> None:
        result = example.build_execution_plan(example.FIXTURE_PLANS["empty"])
        self.assertTrue(result["valid"])
        self.assertEqual(result["task_count"], 0)
        self.assertEqual(result["execution_order"], [])
        self.assertEqual(result["formatted_order"], "(empty)")
        self.assertEqual(result["steps"], [])

    def test_duplicate_task_ids_rejected(self) -> None:
        with self.assertRaises(example.PlanValidationError) as ctx:
            example.build_execution_plan(example.FIXTURE_PLANS["duplicate_id"])

        self.assertEqual(ctx.exception.error_type, "duplicate_task_id")
        self.assertEqual(ctx.exception.details["duplicate_id"], "A")
        self.assertIn("'A'", ctx.exception.message)

    def test_invalid_inputs_and_taskspec_support(self) -> None:
        invalid_plans = [
            (None, "invalid_structure"),
            ("A -> B", "invalid_structure"),
            ({"id": "A"}, "invalid_structure"),
            (["A"], "invalid_structure"),
            ([{"id": ""}], "invalid_task_id"),
            ([{"id": " A "}], "invalid_task_id"),
            ([{"id": "A", "depends_on": "B"}], "invalid_dependency_list"),
            ([{"id": "A", "depends_on": [""]}], "invalid_dependency_id"),
            ([{"id": "A", "depends_on": [" B "]}], "invalid_dependency_id"),
            ([{"id": "A", "agent": 123}], "invalid_structure"),
        ]
        for bad_plan, expected_error_type in invalid_plans:
            with self.subTest(bad_plan=bad_plan):
                with self.assertRaises(example.PlanValidationError) as ctx:
                    example.build_execution_plan(bad_plan)  # type: ignore[arg-type]
                self.assertEqual(ctx.exception.error_type, expected_error_type)

        spec_plan = [
            example.TaskSpec(task_id="A", depends_on=(), agent="FirstAgent"),
            example.TaskSpec(task_id="B", depends_on=("A",), agent="SecondAgent"),
        ]
        spec_result = example.build_execution_plan(spec_plan)
        self.assertEqual(spec_result["execution_order"], ["A", "B"])

    def test_worked_core_demo_regression(self) -> None:
        demo = example.run_core_demo()
        self.assertTrue(demo["valid_chain"]["valid"])
        self.assertEqual(demo["valid_chain"]["execution_order"], ["A", "B", "C"])
        self.assertFalse(demo["cycle"]["valid"])
        self.assertEqual(demo["cycle"]["error_type"], "cycle_detected")
        self.assertFalse(demo["missing_dependency"]["valid"])
        self.assertEqual(demo["missing_dependency"]["error_type"], "missing_dependency")
        self.assertEqual(
            demo["missing_dependency"]["details"]["missing_dependencies"],
            [{"task_id": "B", "missing_dependency": "X"}],
        )

    def test_cli_normal_boundary_and_failure_modes(self) -> None:
        # Normal valid fixture -> exit 0
        out_valid = io.StringIO()
        with contextlib.redirect_stdout(out_valid):
            code_valid = example.main(["--fixture", "valid_chain"])
        self.assertEqual(code_valid, 0)
        self.assertEqual(json.loads(out_valid.getvalue())["execution_order"], ["A", "B", "C"])

        # Boundary empty fixture -> exit 0
        out_empty = io.StringIO()
        with contextlib.redirect_stdout(out_empty):
            code_empty = example.main(["--fixture", "empty"])
        self.assertEqual(code_empty, 0)
        self.assertEqual(json.loads(out_empty.getvalue())["execution_order"], [])

        # Failure: cycle fixture -> exit 1
        err_cycle = io.StringIO()
        with contextlib.redirect_stderr(err_cycle):
            code_cycle = example.main(["--fixture", "cycle"])
        self.assertEqual(code_cycle, 1)
        self.assertEqual(json.loads(err_cycle.getvalue())["error_type"], "cycle_detected")

        # Failure: missing dependency fixture -> exit 1
        err_missing = io.StringIO()
        with contextlib.redirect_stderr(err_missing):
            code_missing = example.main(["--fixture", "missing_dependency"])
        self.assertEqual(code_missing, 1)
        self.assertEqual(
            json.loads(err_missing.getvalue())["error_type"], "missing_dependency"
        )

        # Failure: malformed JSON string -> exit 1
        err_json = io.StringIO()
        with contextlib.redirect_stderr(err_json):
            code_json = example.main(["--plan-json", "{bad json"])
        self.assertEqual(code_json, 1)
        self.assertEqual(json.loads(err_json.getvalue())["error_type"], "invalid_json")

        # Failure: mutually exclusive flags -> exit 2
        err_args = io.StringIO()
        with contextlib.redirect_stderr(err_args):
            with self.assertRaises(SystemExit) as exit_ctx:
                example.main(["--fixture", "valid_chain", "--plan-json", "[]"])
        self.assertNotEqual(exit_ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
