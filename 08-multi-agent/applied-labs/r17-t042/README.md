# Applied lab R17-T042: validate a task plan before agents run

Lesson: [Multi-agent design patterns](../../README.md)

> **Simulation only.** Tasks are plain strings in a Python dictionary. No agent,
> model, cloud service or orchestrator is started, and nothing is executed.

## What this shows

The lesson describes agents that hand work to each other, for example in the
refund scenario where one agent's output is another agent's input. Before
those hand-offs can happen safely, an orchestrator needs a dependency graph it
can trust:

- every dependency must name a task that exists in the plan;
- the graph must have no cycle, or the agents would wait on each other forever;
- tasks must run in an order where each task comes after its dependencies.

`example.py` performs exactly this check on a small plan.

| Plan | Result |
|---|---|
| `{"A": [], "B": ["A"], "C": ["B"]}` | order `A, B, C` |
| `{"A": ["B"], "B": ["A"]}` (A→B→A) | rejected: `CycleError` for `["A", "B"]` |
| `{"A": [], "B": ["A", "Z"]}` | rejected: `UnknownDependencyError`, task `B` depends on unknown `Z` |

## Comparing two approaches

The same fixtures go through two implementations that share no code:

- `order_plan`: Kahn's algorithm (in-degree count plus a priority queue).
- `order_plan_reference`: a simpler loop that picks the alphabetically first
  task whose dependencies are all done, and reports a cycle when nothing can
  be picked.

Both are compared with `EXPECTED`, a hand-written table of expected results.
Ties are broken alphabetically, so both approaches produce one deterministic
order. When two problems are present, the unknown dependency is reported
before any cycle.

## Run it

Prerequisites: Python 3.9 or later. Standard library only.

From the repository root:

```bash
python3 08-multi-agent/applied-labs/r17-t042/example.py
python3 -m unittest discover -s 08-multi-agent/applied-labs/r17-t042 -p "test_*.py"
```

Expected end of the first command's output:

```text
cycle A->B->A              ('CycleError', ['A', 'B'])   ...  yes
unknown dependency         ('UnknownDependencyError', {'B': ['Z']})  ...  yes
all cases agree
```

The test run reports `Ran 10 tests` and `OK`. It exits non-zero if any
assertion fails.

## Where the simplification stops

- Tasks are never executed. Real orchestration also needs retries, timeouts,
  partial failure handling and passing results between agents.
- The plan is static. Agents that add tasks at run time need the check to be
  re-run on every change.
- The ordering is sequential. It does not schedule independent tasks (B and C
  in the diamond fixture) in parallel, although a real orchestrator could.
- Nothing here measures the behaviour of any agent framework or model.
