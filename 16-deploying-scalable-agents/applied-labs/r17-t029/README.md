# Applied Lab R17-T029: Trace Aggregation — Evaluation Experiment

> **SIMULATION / MOCK:** This lab is a pure-Python local simulation using synthetic trace dictionaries. It does not connect to OpenTelemetry collectors, Azure Monitor, or Microsoft Foundry, and makes no claims about real hardware, cloud service behavior, or trained-model performance.

## How This Illustrates Lesson 16 (and Where Its Simplifications Stop)

Lesson 16 ([Deploying Scalable Agents with Microsoft Foundry](../../README.md)) emphasizes **observability** by correlation/request ID, tracking latency (`duration_ms`), tool-call counts, and success/failure status without exposing sensitive prompt payloads, and handling partial/failed executions cleanly.

- **What this lab illustrates:**
  - Grouping synthetic events by `request_id` to compute `duration_ms`, `tool_calls`, and `status`.
  - Redacting/ignoring raw `prompt` fields so aggregated metrics contain zero prompt contents.
  - Marking missing `end` events as `"incomplete"` with `duration_ms=None` instead of assigning a misleading `0` duration.
  - Comparing three controlled input sizes (`3`, `30`, and `300` synthetic requests) to show exact correctness alongside linear `O(E)` processing work and `O(R)` retained summary records (trade-off: avoiding raw event retention saves memory per event, while summary state still grows linearly with active/distinct `request_id`s).
- **Where its simplifications stop:**
  - Uses deterministic in-memory dictionaries rather than distributed OpenTelemetry spans across asynchronous services.
  - Assumes timestamps per `request_id` are validated in milliseconds rather than synchronized across multiple hosts.

## Prerequisites

- Python 3 standard library only (no `pip install`, Azure subscription, API keys, or network access).

## Exact Invocation

```bash
python3 16-deploying-scalable-agents/applied-labs/r17-t029/example.py
python3 -m unittest discover -s 16-deploying-scalable-agents/applied-labs/r17-t029 -p "test_*.py" -v
```

## Fixtures and Expected Output

Fixture trace batch (`FIXTURE_TRACES`):
- Request `A`: `start` at `100ms`, two `tool_call` events, `end` at `112ms` (`status="success"`) -> `duration_ms=12`, `tool_calls=2`.
- Request `B`: `start` at `200ms`, one `tool_call` event, `end` at `209ms` (`status="failure"`) -> `duration_ms=9`, `tool_calls=1`.
- Request `C`: `start` at `300ms`, one `tool_call` event, missing `end` event -> `status="incomplete"`, `duration_ms=None`, `tool_calls=1`.

```text
SIMULATION / MOCK — synthetic local trace aggregator, no OTel or cloud service.
[fixture:A] status=success complete=True duration_ms=12 tool_calls=2 has_prompt=False
[fixture:B] status=failure complete=True duration_ms=9 tool_calls=1 has_prompt=False
[fixture:C] status=incomplete complete=False duration_ms=None tool_calls=1 has_prompt=False
Experiment (3 controlled input sizes):
[small_3_requests] requests=3 events=9 operations=21 retained_records=3 incomplete=1 prompt_leaked=False correctness_ok=True
[medium_30_requests] requests=30 events=90 operations=210 retained_records=30 incomplete=10 prompt_leaked=False correctness_ok=True
[large_300_requests] requests=300 events=900 operations=2100 retained_records=300 incomplete=100 prompt_leaked=False correctness_ok=True
```
