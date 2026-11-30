"""R17-T044: bounded conversation memory with a step-by-step state trace.

Lesson: 11-agentic-protocols ("Using Agentic Protocols (MCP, A2A and NLWeb)").

In A2A, the Agent Executor passes the context of the user chat to a remote
agent. This lab models the piece of the client that decides *which* context
goes out:

* it stores at most ``capacity`` (default 3) conversation records, in arrival
  order, and drops the oldest when a new one arrives;
* ``snapshot()`` returns a copy. A caller (for example, code that builds the
  message for the remote agent) can change that copy without changing the
  stored memory.

Focus: after every ``add`` the state is recorded in a trace. The invariant
links each traced state to the inputs and to the final output:

    state after step i == inputs[max(0, i - capacity + 1) : i + 1]
    len(state) <= capacity
    final snapshot == state after the last step

SIMULATION ONLY. Records are plain strings. No MCP or A2A server, network
connection, authentication or model is involved, and nothing is sent anywhere.

Run:  python3 11-agentic-protocols/applied-labs/r17-t044/example.py
"""

from __future__ import annotations

import sys
from collections import deque
from dataclasses import dataclass


class BoundedMemory:
    """Keeps the newest ``capacity`` records in arrival order."""

    def __init__(self, capacity: int = 3):
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise TypeError("capacity must be an int")
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self._records: deque[str] = deque(maxlen=capacity)

    def add(self, record: str) -> str | None:
        """Store a record. Return the evicted record, or None."""
        evicted = self._records[0] if len(self._records) == self.capacity else None
        self._records.append(record)
        return evicted

    def snapshot(self) -> list[str]:
        """Return a copy of the stored records, oldest first."""
        return list(self._records)


@dataclass(frozen=True)
class Step:
    step: int
    added: str
    evicted: str | None
    state: tuple[str, ...]


def run_with_trace(inputs: list[str], capacity: int = 3) -> tuple[list[str], list[Step]]:
    """Add each input and record the state after every step."""
    memory = BoundedMemory(capacity)
    trace = []
    for i, record in enumerate(inputs):
        evicted = memory.add(record)
        trace.append(Step(i, record, evicted, tuple(memory.snapshot())))
    return memory.snapshot(), trace


def invariant_violations(inputs: list[str], trace: list[Step], final: list[str],
                         capacity: int = 3) -> list[str]:
    """Return a description of every place the invariant fails (empty = holds)."""
    problems = []
    if len(trace) != len(inputs):
        problems.append(f"trace has {len(trace)} steps for {len(inputs)} inputs")
    for s in trace:
        expected = tuple(inputs[max(0, s.step - capacity + 1): s.step + 1])
        if s.state != expected:
            problems.append(f"step {s.step}: state {list(s.state)} != {list(expected)}")
        if len(s.state) > capacity:
            problems.append(f"step {s.step}: {len(s.state)} records > capacity {capacity}")
        want_evicted = inputs[s.step - capacity] if s.step >= capacity else None
        if s.evicted != want_evicted:
            problems.append(f"step {s.step}: evicted {s.evicted!r} != {want_evicted!r}")
    last = list(trace[-1].state) if trace else []
    if final != last:
        problems.append(f"final {final} != last traced state {last}")
    return problems


FIXTURE = ["A", "B", "C", "D"]
EXPECTED_FINAL = ["B", "C", "D"]


def main() -> int:
    print("R17-T044 bounded memory state trace (simulation; nothing is sent to any agent)")
    final, trace = run_with_trace(FIXTURE)
    print(f"inputs: {FIXTURE}  capacity: 3")
    for s in trace:
        print(f"  step {s.step}: add {s.added!r:5} evicted {s.evicted!r:6} state {list(s.state)}")

    memory = BoundedMemory()
    for record in FIXTURE:
        memory.add(record)
    outgoing = memory.snapshot()
    outgoing.append("INJECTED")  # a caller changes its copy
    copy_safe = memory.snapshot() == EXPECTED_FINAL

    problems = invariant_violations(FIXTURE, trace, final)
    print(f"expected final: {EXPECTED_FINAL}  actual final: {final}")
    print(f"caller changed its copy; stored memory still {memory.snapshot()}")
    print(f"invariant holds: {not problems}")
    ok = final == EXPECTED_FINAL and copy_safe and not problems
    print("all cases agree" if ok else "MISMATCH: " + "; ".join(problems))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
