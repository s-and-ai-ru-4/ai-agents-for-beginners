# Applied Lab R17-T028: Bounded Agent Loop — Failure and Recovery

> **SIMULATION / MOCK:** This lab is a pure-Python scripted agent simulation. It uses local in-memory fixtures and mock tool recorders only; it makes no LLM, cloud, hardware, or network calls and makes no claims about real hardware, cloud service behavior, or trained-model performance.

## How This Illustrates Lesson 14 (and Where Its Simplifications Stop)

Lesson 14 ([Exploring Microsoft Agent Framework](../../README.md)) highlights **durability, observability, and control**: agent workflows should enforce execution limits, record every step and tool call, and recover cleanly when an error occurs.

- **What this lab illustrates:**
  - Strict step budget (`MAX_STEPS = 3`) preventing runaway/endless plans (`status="budget_exceeded"` without pulling a 4th action).
  - Explicit termination (`"stop"`) with zero tool invocations after stopping.
  - Explicit validation of invalid/missing inputs (`None` plan, empty plan, unknown action) with clear `AgentInputError` explanations and clean per-request recovery on the next valid input.
- **Where its simplifications stop:**
  - Actions come from a scripted Python iterable rather than a live LLM or `ChatAgent`.
  - Tools are synchronous mock callables (`make_recording_tools`) rather than real APIs, Foundry Hosted Agents, or OpenTelemetry spans.

## Prerequisites

- Python 3 standard library only (no `pip install`, API keys, GPU, or network access).

## Exact Invocation

```bash
python3 14-microsoft-agent-framework/applied-labs/r17-t028/example.py
python3 -m unittest discover -s 14-microsoft-agent-framework/applied-labs/r17-t028 -p "test_*.py" -v
```

## Fixtures and Expected Output

Running `example.py` executes 7 deterministic requests (`normal`, `endless`, `stop_early`, `missing_plan`, `recovery_after_missing`, `invalid_action`, `recovery_after_invalid_action`):

```text
SIMULATION / MOCK — scripted agent, no real model or service.
MAX_STEPS=3
[normal] status=stopped steps=3 trace=['inspect', 'answer', 'stop'] tool_calls=['inspect', 'answer'] recovered_after_error=False
[endless] status=budget_exceeded steps=3 trace=['inspect', 'inspect', 'inspect'] tool_calls=['inspect', 'inspect', 'inspect'] recovered_after_error=False
[stop_early] status=stopped steps=1 trace=['stop'] tool_calls=[] recovered_after_error=False
[missing_plan] status=error recorded_tool_log=[] error=AgentInputError: Missing plan: expected a non-empty iterable of actions, got None.
[recovery_after_missing] status=stopped steps=3 trace=['inspect', 'answer', 'stop'] tool_calls=['inspect', 'answer'] recovered_after_error=True
[invalid_action] status=error recorded_tool_log=['inspect'] error=AgentInputError: Invalid action 'delete_db' at step 2: allowed actions are ('inspect', 'answer', 'stop').
[recovery_after_invalid_action] status=stopped steps=3 trace=['inspect', 'answer', 'stop'] tool_calls=['inspect', 'answer'] recovered_after_error=True
```
