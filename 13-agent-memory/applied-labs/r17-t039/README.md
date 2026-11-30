# Applied lab R17-T039: bounded short-term memory and its boundary cases

Lesson: [Memory for AI Agents](../../README.md)

> **Simulation only.** Memory is a Python list inside one process. It is not
> persisted and is not connected to Agent Framework, Mem0, Cognee, a model or
> any memory service.

## What this shows

The lesson describes **short-term memory** as the context of the current
conversation, kept for one session. A real agent cannot keep every turn, so it
needs a retention policy. This lab uses the smallest useful one:

- keep at most **3** conversation records;
- keep them in **arrival order** and drop the **oldest** first;
- `records()` returns a **copy**, so only the memory object can change what is
  stored.

Adding `A, B, C, D` keeps `B, C, D`.

## The exact boundary decision

"At most three" allows exactly three. A record is dropped only when a new one
arrives **and** the memory is already full:

| Records added | Length before | Dropped | Stored |
|---|---|---|---|
| `A, B, C` (3rd add) | 2 | nothing | `A, B, C` |
| `A, B, C, D` (4th add) | 3 | `A` | `B, C, D` |

The code checks `len == capacity` before appending, not `len >= capacity - 1`.
The evidence runner changes it to `capacity - 1` on purpose. That keeps only 2
records, and the boundary tests fail as they should.

## Fixture: smallest valid, boundary and invalid cases

| Kind | Input | Expected |
|---|---|---|
| smallest valid | nothing | `[]` |
| smallest valid | `A` | `[A]` |
| boundary | `A, B, C` | `[A, B, C]` |
| boundary | `A, B, C, D` | `[B, C, D]` |
| boundary | `A, A, A, A` | `[A, A, A]` (duplicates are separate turns) |
| invalid | `None` | `TypeError` |
| invalid | `""` or `"   "` | `ValueError` (a blank turn would push real turns out) |

A rejected record leaves memory unchanged. Capacity must be an `int` of at
least 1.

## Run it

Prerequisites: Python 3.9 or later. Standard library only.

From the repository root:

```bash
python3 13-agent-memory/applied-labs/r17-t039/example.py
python3 -m unittest discover -s 13-agent-memory/applied-labs/r17-t039 -p "test_*.py"
```

The first command prints every fixture row with expected and actual values,
and ends with `all cases agree`. The test run reports `Ran 15 tests` and `OK`.
It exits non-zero if any assertion fails.

## Where the simplification stops

- It counts records, not tokens. Real context limits are measured in tokens,
  and one long turn can use more space than several short ones.
- It drops old turns outright. It does not summarise them or move them into
  long-term memory, as the lesson's long-term memory section describes.
- It is not persistent and not thread-safe.
