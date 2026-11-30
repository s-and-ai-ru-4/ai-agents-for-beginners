from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field


@dataclass(frozen=True)
class RetentionPolicy:
    """Extracted ownership and windowing responsibility for bounded conversation records."""

    max_records: int = 3

    def __post_init__(self) -> None:
        if isinstance(self.max_records, bool) or self.max_records < 0:
            raise ValueError("max_records must be a non-negative integer")

    def enforce_window(self, records: deque[str], item: str) -> list[str]:
        records.append(item)
        if self.max_records == 0:
            records.clear()
        else:
            while len(records) > self.max_records:
                records.popleft()
        return list(records)


@dataclass
class BoundedConversationMemory:
    """In-memory local fixture retaining at most three conversation records in arrival order."""

    policy: RetentionPolicy = field(default_factory=RetentionPolicy)
    _items: deque[str] = field(default_factory=deque, init=False, repr=False)

    def add(self, record: str) -> list[str]:
        return list(self.policy.enforce_window(self._items, record))

    def snapshot(self) -> list[str]:
        return list(self._items)


def _baseline_add(stored: list[str], record: str, max_records: int = 3) -> list[str]:
    stored.append(record)
    if max_records == 0:
        stored.clear()
    elif len(stored) > max_records:
        del stored[:-max_records]
    return list(stored)


def prove_equivalence() -> dict[str, object]:
    sequence = ["A", "B", "C", "D"]
    baseline_log: list[str] = []
    baseline_snapshots: list[list[str]] = []
    for item in sequence:
        baseline_snapshots.append(_baseline_add(baseline_log, item, max_records=3))

    memory = BoundedConversationMemory()
    refactored_snapshots: list[list[str]] = []
    for item in sequence:
        refactored_snapshots.append(memory.add(item))

    return {
        "input_sequence": sequence,
        "baseline_final": baseline_snapshots[-1],
        "refactored_final": refactored_snapshots[-1],
        "equivalent_stepwise": baseline_snapshots == refactored_snapshots,
    }


if __name__ == "__main__":
    print(prove_equivalence())
