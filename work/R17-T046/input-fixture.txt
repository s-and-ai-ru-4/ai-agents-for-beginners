events = [
    # Request A: successful request
    {"request_id": "A", "event": "start", "timestamp": 100, "prompt": "private prompt"},
    {"request_id": "A", "event": "tool_call", "timestamp": 103, "tool": "search"},
    {"request_id": "A", "event": "tool_call", "timestamp": 108, "tool": "calculator"},
    {"request_id": "A", "event": "end", "timestamp": 112},

    # Request B: failed request
    {"request_id": "B", "event": "start", "timestamp": 200},
    {"request_id": "B", "event": "tool_call", "timestamp": 204, "tool": "search"},
    {"request_id": "B", "event": "error", "timestamp": 207},

    # Request C: incomplete request (no end event)
    {"request_id": "C", "event": "start", "timestamp": 300},
    {"request_id": "C", "event": "tool_call", "timestamp": 305, "tool": "search"},
]


def analyze_events(events):
    requests = {}

    for event in events:
        request_id = event["request_id"]

        if request_id not in requests:
            requests[request_id] = []

        requests[request_id].append(event)

    report = []

    for request_id, request_events in requests.items():
        start_time = None
        end_time = None
        tool_calls = 0
        failed = False

        for event in request_events:
            if event["event"] == "start":
                start_time = event["timestamp"]

            elif event["event"] == "tool_call":
                tool_calls += 1

            elif event["event"] == "end":
                end_time = event["timestamp"]

            elif event["event"] == "error":
                failed = True
                end_time = event["timestamp"]

        if failed:
            status = "failed"
        elif end_time is None:
            status = "incomplete"
        else:
            status = "success"

        if start_time is not None and end_time is not None:
            duration = end_time - start_time
        else:
            duration = None

        report.append({
            "request_id": request_id,
            "duration_ms": duration,
            "tool_calls": tool_calls,
            "status": status
        })

    return report


if __name__ == "__main__":
    for result in analyze_events(events):
        print(result)