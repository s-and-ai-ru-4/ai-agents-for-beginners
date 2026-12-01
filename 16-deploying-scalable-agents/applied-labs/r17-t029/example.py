"""SIMULATION / MOCK — synthetic local trace aggregator, no OTel or cloud service.

Trace aggregation evaluation experiment for R17-T029.
Uses pure Python standard library only: no LLM, no API keys, no network,
and no external observability backend.
"""

from __future__ import annotations

from collections.abc import Iterable
import json
from typing import Any

VALID_EVENTS = ("start", "tool_call", "end")
VALID_END_STATUSES = ("success", "failure")
PROMPT_FORBIDDEN_FIELDS = ("prompt", "prompt_text", "messages", "input_text")

FIXTURE_TRACES: list[dict[str, Any]] = [
    {
        "request_id": "A",
        "event": "start",
        "timestamp_ms": 100,
        "prompt": "SECRET_PROMPT_A: check my order status",
    },
    {
        "request_id": "A",
        "event": "tool_call",
        "timestamp_ms": 103,
        "tool": "get_order",
    },
    {
        "request_id": "A",
        "event": "tool_call",
        "timestamp_ms": 108,
        "tool": "check_policy",
    },
    {
        "request_id": "A",
        "event": "end",
        "timestamp_ms": 112,
        "status": "success",
    },
    {
        "request_id": "B",
        "event": "start",
        "timestamp_ms": 200,
        "prompt": "SECRET_PROMPT_B: issue refund",
    },
    {
        "request_id": "B",
        "event": "tool_call",
        "timestamp_ms": 204,
        "tool": "get_order",
    },
    {
        "request_id": "B",
        "event": "end",
        "timestamp_ms": 209,
        "status": "failure",
    },
    {
        "request_id": "C",
        "event": "start",
        "timestamp_ms": 300,
        "prompt": "SECRET_PROMPT_C: never finished",
    },
    {
        "request_id": "C",
        "event": "tool_call",
        "timestamp_ms": 305,
        "tool": "search_docs",
    },
]


def aggregate_traces_with_metrics(
    events: Iterable[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    """Aggregate local trace events by request_id without retaining prompt contents.

    Args:
        events: Iterable of synthetic trace dicts containing ``request_id``,
            ``event`` (``"start"``, ``"tool_call"``, ``"end"``), and
            ``timestamp_ms``. Optional ``prompt`` fields are ignored/redacted.

    Returns:
        Tuple of ``(summaries_by_request_id, metrics)`` where each summary has
        ``request_id``, ``status`` (``"success"``, ``"failure"``, or
        ``"incomplete"``), ``complete`` (bool), ``duration_ms`` (int or None),
        and ``tool_calls`` (int). Missing end events are marked
        ``"incomplete"`` with ``duration_ms=None`` rather than ``0``.
    """
    state: dict[str, dict[str, Any]] = {}
    events_processed = 0
    operations = 0

    for record in events:
        events_processed += 1
        req_id = record.get("request_id")
        event_type = record.get("event")
        ts = record.get("timestamp_ms")

        if not isinstance(req_id, str) or not req_id:
            raise ValueError(f"Invalid request_id: {req_id!r}")
        if event_type not in VALID_EVENTS:
            raise ValueError(f"Unsupported event type: {event_type!r}")
        if not isinstance(ts, int) or isinstance(ts, bool) or ts < 0:
            raise ValueError(f"Invalid timestamp_ms for {req_id}: {ts!r}")

        operations += 1
        entry = state.get(req_id)
        if entry is None:
            entry = {
                "request_id": req_id,
                "start_ms": None,
                "end_ms": None,
                "tool_calls": 0,
                "end_status": None,
            }
            state[req_id] = entry

        if event_type == "start":
            entry["start_ms"] = ts
            operations += 1
        elif event_type == "tool_call":
            entry["tool_calls"] += 1
            operations += 1
        elif event_type == "end":
            end_status = record.get("status")
            if end_status not in VALID_END_STATUSES:
                raise ValueError(f"Invalid end status for {req_id}: {end_status!r}")
            entry["end_ms"] = ts
            entry["end_status"] = end_status
            operations += 1

    summaries: dict[str, dict[str, Any]] = {}
    for req_id, entry in state.items():
        start_ms = entry["start_ms"]
        end_ms = entry["end_ms"]
        operations += 1

        if start_ms is not None and end_ms is not None:
            if end_ms < start_ms:
                raise ValueError(
                    f"End timestamp ({end_ms}ms) precedes start ({start_ms}ms) for {req_id}"
                )
            summaries[req_id] = {
                "request_id": req_id,
                "status": entry["end_status"],
                "complete": True,
                "duration_ms": end_ms - start_ms,
                "tool_calls": entry["tool_calls"],
            }
        else:
            summaries[req_id] = {
                "request_id": req_id,
                "status": "incomplete",
                "complete": False,
                "duration_ms": None,
                "tool_calls": entry["tool_calls"],
            }

    metrics = {
        "events_processed": events_processed,
        "requests_aggregated": len(summaries),
        "operations_count": operations,
        "retained_summary_records": len(summaries),
    }
    return summaries, metrics


def aggregate_traces(events: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Aggregate local trace events by request_id without prompt contents."""
    summaries, _ = aggregate_traces_with_metrics(events)
    return summaries


def build_scaled_batch(multiplier: int) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Build deterministic scaled copies of the A/B/C fixture and expected outputs."""
    events: list[dict[str, Any]] = []
    expected: dict[str, dict[str, Any]] = {}
    base_expected = {
        "A": {"status": "success", "complete": True, "duration_ms": 12, "tool_calls": 2},
        "B": {"status": "failure", "complete": True, "duration_ms": 9, "tool_calls": 1},
        "C": {"status": "incomplete", "complete": False, "duration_ms": None, "tool_calls": 1},
    }

    for batch_idx in range(multiplier):
        prefix = "" if multiplier == 1 else f"b{batch_idx:03d}-"
        for record in FIXTURE_TRACES:
            copied = dict(record)
            copied["request_id"] = f"{prefix}{record['request_id']}"
            events.append(copied)
        for req_name, exp in base_expected.items():
            full_id = f"{prefix}{req_name}"
            expected[full_id] = {"request_id": full_id, **exp}

    return events, expected


def contains_prompt_leak(summaries: dict[str, dict[str, Any]]) -> bool:
    """Return True if any forbidden prompt field or secret marker appears in output."""
    for summary in summaries.values():
        if any(field in summary for field in PROMPT_FORBIDDEN_FIELDS):
            return True
    serialized = json.dumps(summaries)
    return "SECRET_PROMPT" in serialized


def run_size_experiment() -> list[dict[str, Any]]:
    """Compare three controlled input sizes (3, 30, 300 requests) on correctness and cost."""
    configs = [
        ("small_3_requests", 1),
        ("medium_30_requests", 10),
        ("large_300_requests", 100),
    ]
    report: list[dict[str, Any]] = []
    for label, multiplier in configs:
        events, expected = build_scaled_batch(multiplier)
        actual, metrics = aggregate_traces_with_metrics(events)
        prompt_leaked = contains_prompt_leak(actual)
        incomplete_ok = all(
            item["duration_ms"] is None
            for item in actual.values()
            if item["status"] == "incomplete"
        )
        correctness_ok = (actual == expected) and (not prompt_leaked) and incomplete_ok
        report.append(
            {
                "config": label,
                "correctness_ok": correctness_ok,
                "prompt_leaked": prompt_leaked,
                "incomplete_marked_none": sum(
                    1 for item in actual.values() if item["status"] == "incomplete"
                ),
                **metrics,
            }
        )
    return report


def main() -> None:
    print("SIMULATION / MOCK — synthetic local trace aggregator, no OTel or cloud service.")
    summaries = aggregate_traces(FIXTURE_TRACES)
    for req_id in ("A", "B", "C"):
        item = summaries[req_id]
        print(
            f"[fixture:{req_id}] status={item['status']} complete={item['complete']} "
            f"duration_ms={item['duration_ms']} tool_calls={item['tool_calls']} "
            f"has_prompt={'prompt' in item}"
        )
    print("Experiment (3 controlled input sizes):")
    for row in run_size_experiment():
        print(
            f"[{row['config']}] requests={row['requests_aggregated']} "
            f"events={row['events_processed']} operations={row['operations_count']} "
            f"retained_records={row['retained_summary_records']} "
            f"incomplete={row['incomplete_marked_none']} "
            f"prompt_leaked={row['prompt_leaked']} correctness_ok={row['correctness_ok']}"
        )


if __name__ == "__main__":
    main()
