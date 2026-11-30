"""Bounded local example of multi-agent dependency-plan validation.

This module extends Lesson 08 (Multi-agent design patterns) by validating a
multi-agent task dependency graph and computing a deterministic topological
execution order before any simulated hand-off or execution occurs.

Validation rules:
1. Validate plan structure and reject duplicate or malformed task IDs.
2. Validate that all referenced dependencies exist before ordering.
3. Compute a deterministic topological execution order using Kahn's algorithm
   with alphabetical task-ID tie-breaking.
4. Detect and report dependency cycles with an explicit cycle path.

All task definitions and agent labels here are deterministic local Python
standard-library fixtures. No LLM, external API, model download, or real agent
runtime is invoked.
"""

from __future__ import annotations

import argparse
import dataclasses
import heapq
import json
import sys
from collections.abc import Mapping, Sequence
from typing import Any


@dataclasses.dataclass(frozen=True)
class TaskSpec:
    """Normalized representation of a single task node in a dependency plan."""

    task_id: str
    depends_on: tuple[str, ...] = ()
    agent: str = "SimulatedAgent"
    description: str = ""


class PlanValidationError(ValueError):
    """Raised when a task dependency plan fails validation."""

    def __init__(
        self,
        error_type: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.error_type = error_type
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Serialize the validation error into a structured dictionary."""
        return {
            "valid": False,
            "error_type": self.error_type,
            "message": self.message,
            "details": self.details,
            "simulated": True,
        }


FIXTURE_PLANS: dict[str, list[dict[str, Any]]] = {
    "valid_chain": [
        {
            "id": "A",
            "agent": "FlightSearchAgent (simulated)",
            "description": "Gather candidate flight schedules",
            "depends_on": [],
        },
        {
            "id": "B",
            "agent": "HotelBookingAgent (simulated)",
            "description": "Select hotel matching flight dates",
            "depends_on": ["A"],
        },
        {
            "id": "C",
            "agent": "ItineraryAuditAgent (simulated)",
            "description": "Confirm combined itinerary constraints",
            "depends_on": ["B"],
        },
    ],
    "cycle": [
        {"id": "A", "agent": "AgentA (simulated)", "depends_on": ["B"]},
        {"id": "B", "agent": "AgentB (simulated)", "depends_on": ["A"]},
    ],
    "missing_dependency": [
        {"id": "A", "agent": "AgentA (simulated)", "depends_on": []},
        {"id": "B", "agent": "AgentB (simulated)", "depends_on": ["X"]},
    ],
    "independent": [
        {"id": "C", "agent": "AnalyticsAgent (simulated)", "depends_on": []},
        {"id": "A", "agent": "NotificationAgent (simulated)", "depends_on": []},
        {"id": "B", "agent": "FeedbackAgent (simulated)", "depends_on": []},
    ],
    "diamond": [
        {"id": "A", "agent": "IntakeAgent (simulated)", "depends_on": []},
        {"id": "B", "agent": "ComplianceAgent (simulated)", "depends_on": ["A"]},
        {"id": "C", "agent": "PaymentAgent (simulated)", "depends_on": ["A"]},
        {"id": "D", "agent": "AuditAgent (simulated)", "depends_on": ["B", "C"]},
    ],
    "empty": [],
    "duplicate_id": [
        {"id": "A", "agent": "AgentA (simulated)", "depends_on": []},
        {"id": "A", "agent": "AgentA_Duplicate (simulated)", "depends_on": []},
    ],
}


def _normalize_tasks(raw_tasks: Sequence[Any]) -> dict[str, TaskSpec]:
    """Parse and validate raw task entries, rejecting duplicates and bad types."""
    if isinstance(raw_tasks, (str, bytes, Mapping)) or not isinstance(
        raw_tasks, Sequence
    ):
        raise PlanValidationError(
            "invalid_structure",
            "Plan must be a list or sequence of task definitions.",
            {"received_type": type(raw_tasks).__name__},
        )

    task_map: dict[str, TaskSpec] = {}
    for idx, entry in enumerate(raw_tasks):
        if isinstance(entry, TaskSpec):
            task_id = entry.task_id
            raw_deps: Sequence[Any] = entry.depends_on
            agent = entry.agent
            description = entry.description
        elif isinstance(entry, Mapping):
            task_id = entry.get("id")
            raw_deps = entry.get("depends_on", [])
            agent = entry.get("agent", "SimulatedAgent")
            description = entry.get("description", "")
        else:
            raise PlanValidationError(
                "invalid_structure",
                f"Task at index {idx} must be a mapping or TaskSpec.",
                {"index": idx, "received_type": type(entry).__name__},
            )

        if not isinstance(task_id, str) or not task_id.strip():
            raise PlanValidationError(
                "invalid_task_id",
                f"Task at index {idx} must define a non-empty string 'id'.",
                {"index": idx, "task_id": task_id},
            )
        if task_id != task_id.strip():
            raise PlanValidationError(
                "invalid_task_id",
                f"Task ID {task_id!r} at index {idx} must not have leading or trailing whitespace.",
                {"index": idx, "task_id": task_id},
            )

        if task_id in task_map:
            raise PlanValidationError(
                "duplicate_task_id",
                f"Duplicate task ID '{task_id}' found at index {idx}.",
                {"duplicate_id": task_id, "index": idx},
            )

        if isinstance(raw_deps, (str, bytes, Mapping)) or not isinstance(
            raw_deps, Sequence
        ):
            raise PlanValidationError(
                "invalid_dependency_list",
                f"Task '{task_id}' has a non-list 'depends_on' field.",
                {"task_id": task_id, "received_type": type(raw_deps).__name__},
            )

        clean_deps: list[str] = []
        for dep_idx, dep_id in enumerate(raw_deps):
            if not isinstance(dep_id, str) or not dep_id.strip():
                raise PlanValidationError(
                    "invalid_dependency_id",
                    f"Task '{task_id}' contains an invalid dependency at position {dep_idx}.",
                    {"task_id": task_id, "dependency_index": dep_idx, "value": dep_id},
                )
            if dep_id != dep_id.strip():
                raise PlanValidationError(
                    "invalid_dependency_id",
                    (
                        f"Task '{task_id}' has dependency {dep_id!r} with leading "
                        "or trailing whitespace."
                    ),
                    {"task_id": task_id, "dependency": dep_id},
                )
            if dep_id not in clean_deps:
                clean_deps.append(dep_id)

        if not isinstance(agent, str) or not isinstance(description, str):
            raise PlanValidationError(
                "invalid_structure",
                f"Task '{task_id}' fields 'agent' and 'description' must be strings.",
                {"task_id": task_id},
            )

        task_map[task_id] = TaskSpec(
            task_id=task_id,
            depends_on=tuple(clean_deps),
            agent=agent,
            description=description,
        )

    return task_map


def _validate_dependencies_exist(task_map: dict[str, TaskSpec]) -> None:
    """Verify every referenced dependency exists before topological ordering."""
    missing: list[dict[str, str]] = []
    for task_id in sorted(task_map):
        for dep_id in task_map[task_id].depends_on:
            if dep_id not in task_map:
                missing.append({"task_id": task_id, "missing_dependency": dep_id})

    if missing:
        first = missing[0]
        raise PlanValidationError(
            "missing_dependency",
            (
                f"Missing dependency detected: task '{first['task_id']}' depends on "
                f"unknown task '{first['missing_dependency']}' (not defined in plan)."
            ),
            {"missing_dependencies": missing},
        )


def _find_cycle_path(
    remaining_ids: set[str],
    dependents: dict[str, list[str]],
) -> list[str]:
    """Find a deterministic cycle path among unscheduled tasks using 3-color DFS."""
    # state: 0 = unvisited, 1 = on current path, 2 = fully explored
    state: dict[str, int] = {tid: 0 for tid in remaining_ids}
    stack: list[str] = []
    stack_pos: dict[str, int] = {}

    def dfs(node: str) -> list[str] | None:
        state[node] = 1
        stack_pos[node] = len(stack)
        stack.append(node)

        for nxt in dependents[node]:
            if nxt not in remaining_ids:
                continue
            if state[nxt] == 1:
                return stack[stack_pos[nxt] :] + [nxt]
            if state[nxt] == 0:
                found = dfs(nxt)
                if found is not None:
                    return found

        stack.pop()
        stack_pos.pop(node)
        state[node] = 2
        return None

    for tid in sorted(remaining_ids):
        if state[tid] == 0:
            cycle = dfs(tid)
            if cycle is not None:
                return cycle

    return sorted(remaining_ids)


def build_execution_plan(raw_tasks: Sequence[Any]) -> dict[str, Any]:
    """Validate a task dependency plan and compute deterministic execution order.

    Args:
        raw_tasks: Sequence of task mappings (``{"id": ..., "depends_on": [...]}``)
            or ``TaskSpec`` objects.

    Returns:
        A deterministic dictionary containing the validated topological
        ``execution_order``, formatted arrow chain, dependency edges, and
        simulated step metadata.

    Raises:
        PlanValidationError: If structure is invalid, task IDs duplicate,
            a dependency is missing, or a cycle exists.
    """
    task_map = _normalize_tasks(raw_tasks)
    if not task_map:
        return {
            "valid": True,
            "task_count": 0,
            "execution_order": [],
            "formatted_order": "(empty)",
            "dependency_edges": [],
            "steps": [],
            "tie_break_rule": "alphabetical task_id via min-heap",
            "simulated": True,
            "simulation_note": (
                "Empty task plan validated locally (0 tasks to schedule); "
                "no live agents or external tools were invoked."
            ),
        }

    # Check missing dependencies explicitly before attempting topological ordering.
    _validate_dependencies_exist(task_map)

    in_degree: dict[str, int] = {tid: 0 for tid in task_map}
    dependents: dict[str, list[str]] = {tid: [] for tid in task_map}
    edges: list[list[str]] = []

    for tid in sorted(task_map):
        for dep_id in sorted(task_map[tid].depends_on):
            dependents[dep_id].append(tid)
            in_degree[tid] += 1
            edges.append([dep_id, tid])

    ready_heap: list[str] = [tid for tid, deg in in_degree.items() if deg == 0]
    heapq.heapify(ready_heap)

    execution_order: list[str] = []
    while ready_heap:
        current = heapq.heappop(ready_heap)
        execution_order.append(current)
        for dependent in dependents[current]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                heapq.heappush(ready_heap, dependent)

    if len(execution_order) != len(task_map):
        remaining_ids = set(task_map) - set(execution_order)
        cycle_path = _find_cycle_path(remaining_ids, dependents)
        cycle_display = " -> ".join(cycle_path)
        raise PlanValidationError(
            "cycle_detected",
            (
                f"Cycle detected in dependency plan: {cycle_display}. "
                "Tasks in a cycle cannot be ordered for execution."
            ),
            {
                "cycle": cycle_path,
                "blocked_tasks": sorted(remaining_ids),
            },
        )

    steps = [
        {
            "step": step_num,
            "task_id": tid,
            "agent": task_map[tid].agent,
            "depends_on": list(task_map[tid].depends_on),
        }
        for step_num, tid in enumerate(execution_order, start=1)
    ]

    return {
        "valid": True,
        "task_count": len(execution_order),
        "execution_order": execution_order,
        "formatted_order": " -> ".join(execution_order),
        "dependency_edges": edges,
        "steps": steps,
        "tie_break_rule": "alphabetical task_id via min-heap",
        "simulated": True,
        "simulation_note": (
            "Local deterministic dependency-plan validation only; "
            "no live agents, LLMs, or external services were executed."
        ),
    }


def run_core_demo() -> dict[str, Any]:
    """Run the three core Lesson 08 scenarios (valid chain, cycle, missing dep)."""
    scenarios: dict[str, Any] = {}
    for name in ("valid_chain", "cycle", "missing_dependency"):
        try:
            scenarios[name] = build_execution_plan(FIXTURE_PLANS[name])
        except PlanValidationError as exc:
            scenarios[name] = exc.to_dict()
    return scenarios


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic multi-agent task dependency-plan validator."
    )
    parser.add_argument(
        "--fixture",
        choices=tuple(FIXTURE_PLANS.keys()),
        help="Validate one named local fixture plan and exit non-zero if rejected.",
    )
    parser.add_argument(
        "--plan-json",
        help="Inline JSON array of task dicts to validate, e.g. '[{\"id\": \"A\", \"depends_on\": []}]'.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the dependency-plan validation lab."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.fixture is not None and args.plan_json is not None:
        parser.error("Provide either --fixture or --plan-json, not both.")

    if args.fixture is None and args.plan_json is None:
        print(json.dumps(run_core_demo(), indent=2))
        return 0

    if args.fixture is not None:
        raw_plan: Any = FIXTURE_PLANS[args.fixture]
    else:
        try:
            raw_plan = json.loads(args.plan_json)
        except json.JSONDecodeError as exc:
            error_payload = {
                "valid": False,
                "error_type": "invalid_json",
                "message": f"Invalid JSON input: {exc}",
                "details": {"position": exc.pos},
                "simulated": True,
            }
            print(json.dumps(error_payload, indent=2), file=sys.stderr)
            return 1

    try:
        result = build_execution_plan(raw_plan)
    except PlanValidationError as exc:
        print(json.dumps(exc.to_dict(), indent=2), file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
