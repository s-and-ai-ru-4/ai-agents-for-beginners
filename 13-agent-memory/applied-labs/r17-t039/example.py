"""R17-T039: bounded short-term conversation memory, with boundary cases.

Lesson: 13-agent-memory ("Memory for AI Agents").

Contract
--------
* Store at most three conversation records, in arrival order.
* When a fourth record arrives, drop the oldest: adding A, B, C, D keeps B, C, D.
* ``records()`` returns a copy, so a caller cannot change stored memory.

The exact boundary decision
---------------------------
"At most three" means a memory that holds exactly three records is still
valid. Eviction happens only when a record arrives *and* the memory is already
full, i.e. when the length would become ``capacity + 1``. So:

* 3rd record: length 2 -> 3, nothing is dropped (boundary, still valid);
* 4th record: length would be 4 > 3, so the oldest record is dropped first.

Input decisions
---------------
* A record must be a ``str`` (TypeError otherwise) and must contain at least
  one non-space character (ValueError otherwise). Empty or blank turns are not
  conversation content and would push real turns out.
* A rejected record leaves memory unchanged.
* Capacity must be an ``int`` of at least 1 (``bool`` is not accepted).

SIMULATION ONLY. This is an in-process list. It is not persisted, shared, or
connected to any agent framework, model or memory service.

Run:  python3 13-agent-memory/applied-labs/r17-t039/example.py
"""

from __future__ import annotations

import sys

CAPACITY = 3


class ConversationMemory:
    def __init__(self, capacity: int = CAPACITY):
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise TypeError("capacity must be an int")
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self._items: list[str] = []

    def add(self, record: str) -> None:
        if not isinstance(record, str):
            raise TypeError(f"record must be str, got {type(record).__name__}")
        if not record.strip():
            raise ValueError("record must not be empty or blank")
        if len(self._items) == self.capacity:  # full: drop oldest first
            self._items.pop(0)
        self._items.append(record)

    def records(self) -> list[str]:
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)


def fill(records: list) -> list[str]:
    memory = ConversationMemory()
    for record in records:
        memory.add(record)
    return memory.records()


# (kind, name, input records, expected records or expected exception name)
FIXTURES = [
    ("smallest valid", "nothing added", [], []),
    ("smallest valid", "one record", ["A"], ["A"]),
    ("boundary", "exactly capacity (3)", ["A", "B", "C"], ["A", "B", "C"]),
    ("boundary", "capacity + 1 (4): contract case", ["A", "B", "C", "D"], ["B", "C", "D"]),
    ("boundary", "duplicates count as records", ["A", "A", "A", "A"], ["A", "A", "A"]),
    ("normal", "many records", list("ABCDEFG"), ["E", "F", "G"]),
    ("invalid", "None record", [None], "TypeError"),
    ("invalid", "empty record", [""], "ValueError"),
    ("invalid", "blank record", ["   "], "ValueError"),
]


def outcome(records: list):
    try:
        return fill(records)
    except (TypeError, ValueError) as exc:
        return type(exc).__name__


def main() -> int:
    print("R17-T039 bounded conversation memory (simulation; in-process list only)")
    print(f"capacity = {CAPACITY}; eviction only when a record arrives and memory is full")
    ok = True
    for kind, name, records, expected in FIXTURES:
        actual = outcome(records)
        good = actual == expected
        ok &= good
        print(f"{kind:<15} {name:<33} in={records!s:<38} expected={expected!s:<18} "
              f"actual={actual!s:<18} {'yes' if good else 'NO'}")

    memory = ConversationMemory()
    for record in "ABCD":
        memory.add(record)
    copy = memory.records()
    copy.append("X")
    copy_safe = memory.records() == ["B", "C", "D"]
    print(f"caller appended to its copy; stored memory still {memory.records()}")
    ok &= copy_safe
    print("all cases agree" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
