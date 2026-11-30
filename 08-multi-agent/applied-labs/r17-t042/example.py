"""R17-T042: validate and order a small multi-agent task plan.

Lesson: 08-multi-agent ("Multi-agent design patterns").

A plan maps each task ID to the IDs of the tasks it depends on, for example
``{"A": [], "B": ["A"], "C": ["B"]}``. Before any agent runs, the plan is
checked for:

* unknown dependencies (a task depends on an ID that is not in the plan),
  reported by the task ID that refers to it;
* cycles (for example A depends on B and B depends on A), which are rejected;

and a valid plan is put into a dependency-respecting execution order.

SIMULATION ONLY: task IDs are plain strings. No agent, model, network service
or orchestrator is started. The example shows the validation step that comes
*before* hand-off between agents; it does not execute the tasks.

Two independent approaches are compared on identical inputs:

* ``order_plan``           - direct implementation (Kahn's algorithm with an
                             in-degree count and a queue);
* ``order_plan_reference`` - a simpler, slower calculation that repeatedly
                             picks every task whose dependencies are already
                             done. It shares no code with ``order_plan``.

Both are also checked against ``EXPECTED`` - an explicit, hand-written table.

Run:  python3 08-multi-agent/applied-labs/r17-t042/example.py
"""

from __future__ import annotations

import heapq
import sys

Plan = dict[str, list[str]]


class PlanError(ValueError):
    """Base class for an invalid plan."""


class UnknownDependencyError(PlanError):
    """A task depends on an ID that is not part of the plan."""

    def __init__(self, missing: dict[str, list[str]]):
        self.missing = missing  # task ID -> unknown dependency IDs
        details = "; ".join(
            f"task {task!r} depends on unknown {deps}" for task, deps in missing.items()
        )
        super().__init__(f"unknown dependency: {details}")


class CycleError(PlanError):
    """The plan contains at least one dependency cycle."""

    def __init__(self, tasks: list[str]):
        self.tasks = tasks  # tasks that could not be ordered
        super().__init__(f"dependency cycle among tasks {tasks}")


def validate_plan(plan: Plan) -> None:
    """Raise UnknownDependencyError if any dependency is not a task in the plan."""
    missing: dict[str, list[str]] = {}
    for task in sorted(plan):
        unknown = sorted(dep for dep in plan[task] if dep not in plan)
        if unknown:
            missing[task] = unknown
    if missing:
        raise UnknownDependencyError(missing)


def order_plan(plan: Plan) -> list[str]:
    """Direct implementation: Kahn's algorithm.

    Ties are broken alphabetically so the order is deterministic.
    Raises UnknownDependencyError or CycleError for an invalid plan.
    """
    validate_plan(plan)
    in_degree = {task: len(set(deps)) for task, deps in plan.items()}
    dependents: dict[str, list[str]] = {task: [] for task in plan}
    for task, deps in plan.items():
        for dep in set(deps):
            dependents[dep].append(task)

    ready = [task for task, count in in_degree.items() if count == 0]
    heapq.heapify(ready)
    order: list[str] = []
    while ready:
        task = heapq.heappop(ready)
        order.append(task)
        for nxt in dependents[task]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                heapq.heappush(ready, nxt)

    if len(order) != len(plan):
        raise CycleError(sorted(t for t in plan if t not in order))
    return order


def order_plan_reference(plan: Plan) -> list[str]:
    """Independent, simpler calculation used only for comparison.

    Each round, pick the alphabetically first task whose dependencies are
    all done. If no task can be picked, the remaining tasks form a cycle.
    O(n^2), which is fine for small plans.
    """
    missing = {}
    for task in sorted(plan):
        unknown = sorted({dep for dep in plan[task]} - set(plan))
        if unknown:
            missing[task] = unknown
    if missing:
        raise UnknownDependencyError(missing)
    done: list[str] = []
    remaining = set(plan)
    while remaining:
        candidates = sorted(t for t in remaining if all(d in done for d in plan[t]))
        if not candidates:
            raise CycleError(sorted(remaining))
        done.append(candidates[0])
        remaining.remove(candidates[0])
    return done


# Explicit expected-result table. "order" is a list, or the name of the
# error class plus the detail the error must carry.
EXPECTED: list[dict] = [
    {"name": "linear A<-B<-C", "plan": {"A": [], "B": ["A"], "C": ["B"]},
     "expect": ["A", "B", "C"]},
    {"name": "same plan, keys shuffled", "plan": {"C": ["B"], "A": [], "B": ["A"]},
     "expect": ["A", "B", "C"]},
    {"name": "diamond", "plan": {"A": [], "B": ["A"], "C": ["A"], "D": ["B", "C"]},
     "expect": ["A", "B", "C", "D"]},
    {"name": "empty plan", "plan": {}, "expect": []},
    {"name": "single task", "plan": {"A": []}, "expect": ["A"]},
    {"name": "cycle A->B->A", "plan": {"A": ["B"], "B": ["A"]},
     "expect": ("CycleError", ["A", "B"])},
    {"name": "self dependency", "plan": {"A": ["A"]},
     "expect": ("CycleError", ["A"])},
    {"name": "unknown dependency", "plan": {"A": [], "B": ["A", "Z"]},
     "expect": ("UnknownDependencyError", {"B": ["Z"]})},
]


def run(func, plan: Plan):
    """Return the order, or (error class name, detail) for an invalid plan."""
    try:
        return func(plan)
    except CycleError as exc:
        return ("CycleError", exc.tasks)
    except UnknownDependencyError as exc:
        return ("UnknownDependencyError", exc.missing)


def main() -> int:
    print("R17-T042 dependency-plan validation (simulation; no agents are run)")
    print(f"{'case':<26} {'expected':<42} {'direct':<42} {'reference':<42} ok")
    all_ok = True
    for row in EXPECTED:
        direct = run(order_plan, row["plan"])
        reference = run(order_plan_reference, row["plan"])
        ok = direct == reference == row["expect"]
        all_ok &= ok
        print(f"{row['name']:<26} {str(row['expect']):<42} {str(direct):<42} "
              f"{str(reference):<42} {'yes' if ok else 'NO'}")
    print("all cases agree" if all_ok else "MISMATCH")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
