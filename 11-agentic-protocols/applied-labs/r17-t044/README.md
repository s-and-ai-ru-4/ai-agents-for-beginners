# Applied lab R17-T044: bounded conversation context with a state trace

Lesson: [Using Agentic Protocols (MCP, A2A and NLWeb)](../../README.md)

> **Simulation only.** Records are plain strings. No MCP or A2A server,
> network connection, authentication or model is used, and nothing is sent to
> another agent.

## What this shows

In A2A, the **Agent Executor** passes the context of the user chat to a remote
agent. Before it sends anything, the client has to decide how much context to
keep, in what order, and who owns it. This lab models that decision:

- **Retention:** keep at most 3 conversation records and drop the oldest.
- **Order:** records stay in arrival order.
- **Ownership:** `snapshot()` returns a copy. Code that builds the outgoing
  message can change its copy, and the stored memory stays the same.

Adding `A, B, C, D` keeps `B, C, D`.

## State trace and invariant

`run_with_trace` records the state after every step:

| step | add | evicted | state |
|---|---|---|---|
| 0 | `A` | none | `[A]` |
| 1 | `B` | none | `[A, B]` |
| 2 | `C` | none | `[A, B, C]` |
| 3 | `D` | `A` | `[B, C, D]` |

`invariant_violations` checks these rules for every step `i`:

```text
state after step i == inputs[max(0, i - capacity + 1) : i + 1]
len(state) <= capacity
evicted at step i  == inputs[i - capacity] when i >= capacity, else None
final snapshot     == state after the last step
```

The tests check the invariant for capacities 1, 2, 3 and 5 with 0 to 8
inputs. They also feed the checker a wrong final output, a wrongly ordered
state and an overfull state, and each must be reported.

## Run it

Prerequisites: Python 3.9 or later. Standard library only.

From the repository root:

```bash
python3 11-agentic-protocols/applied-labs/r17-t044/example.py
python3 -m unittest discover -s 11-agentic-protocols/applied-labs/r17-t044 -p "test_*.py"
```

The first command prints the trace above and ends with `invariant holds: True`
and `all cases agree`. The test run reports `Ran 9 tests` and `OK`. It exits
non-zero if any assertion fails.

## Where the simplification stops

- Records are strings. Real A2A messages carry roles, parts and metadata, and
  a real client would trim by tokens, not by message count.
- Nothing is serialised or sent, so this says nothing about protocol
  transport, authentication, streaming or the Event Queue.
- Memory is held in one process and is not thread-safe or persistent.
