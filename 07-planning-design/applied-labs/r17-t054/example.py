"""R17-T054: dependency-plan validation (local simulation, standard library only).

Contract
  - A plan is a dict: task id -> list of dependency task ids.
  - validate_plan(plan) returns a topological order, or raises PlanError.
  - Unknown dependencies are reported BY TASK ID (which task, which missing dep).
  - Cycles are rejected and the cycle path is reported.
  - Boundary policy: an empty plan is valid and returns []; self-dependency is a cycle.
  - Deterministic: among ready tasks, the alphabetically smallest ID goes first.

SIMULATION: nothing is executed. This only validates and orders a plan.
"""
from __future__ import annotations

import heapq


class PlanError(ValueError):
    pass


class UnknownDependencyError(PlanError):
    def __init__(self, missing):
        # missing: list of (task_id, unknown_dependency_id)
        self.missing = missing
        super().__init__("unknown dependency: " + ", ".join(f"{t} -> {d}" for t, d in missing))


class CycleError(PlanError):
    def __init__(self, cycle):
        self.cycle = cycle
        super().__init__("cycle detected: " + " -> ".join(cycle))


def _find_cycle(plan):
    """Return one cycle as a list like ['A', 'B', 'A'] (plan has no unknown deps here)."""
    state = {}  # id -> 1 visiting, 2 done
    stack = []

    def visit(node):
        state[node] = 1
        stack.append(node)
        for dep in sorted(plan[node]):
            if state.get(dep) == 1:
                return stack[stack.index(dep):] + [dep]
            if dep not in state:
                found = visit(dep)
                if found:
                    return found
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(plan):
        if node not in state:
            found = visit(node)
            if found:
                return found
    return []


def validate_plan(plan: dict) -> list:
    """Validate the plan and return an execution order (dependencies first)."""
    if not isinstance(plan, dict):
        raise TypeError("plan must be a dict of task id -> list of dependency ids")

    # Check 1: unknown dependencies, reported by task ID (checked BEFORE cycles).
    missing = [(t, d) for t in sorted(plan) for d in plan[t] if d not in plan]
    if missing:
        raise UnknownDependencyError(missing)

    # Check 2: Kahn's algorithm; leftover tasks mean a cycle.
    indegree = {t: len(set(deps)) for t, deps in plan.items()}
    dependents = {t: [] for t in plan}
    for t, deps in plan.items():
        for d in set(deps):
            dependents[d].append(t)

    ready = [t for t, n in indegree.items() if n == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        t = heapq.heappop(ready)
        order.append(t)
        for nxt in dependents[t]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(ready, nxt)

    if len(order) != len(plan):
        raise CycleError(_find_cycle(plan))
    return order


FIXTURE = {"A": [], "B": ["A"], "C": ["B"]}

if __name__ == "__main__":
    print("fixture:", FIXTURE)
    print("order:", validate_plan(FIXTURE))
    for name, plan in [("cycle", {"A": ["B"], "B": ["A"]}),
                       ("unknown dependency", {"A": [], "B": ["Z"]})]:
        try:
            validate_plan(plan)
        except PlanError as e:
            print(f"{name}: {type(e).__name__}: {e}")