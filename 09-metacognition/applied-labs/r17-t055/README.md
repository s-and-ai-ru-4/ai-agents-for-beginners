Purpose: the thresholds (confidence >= 0.8 and evidence >= 2 answers; 0.79 or one evidence item goes to review; confidence outside 0..1 is rejected).
Interface: the service is any Callable[[str], dict], and local_adapter is the deterministic offline adapter.
How to run: the commands from Step 5.
Fixture and expected output: copy the output of example.py (the five fixture queries plus unknown_query).
Failure policy: service error or malformed response goes to review (fail closed).
What this mock does NOT establish: copy the five MOCK_LIMITS items (calibration, evidence quality, latency and limits, auth/outages/schema changes, non-determinism).
Limits: a simulation only. No model, network, hardware or cloud service, and no claim about real model performance.
Prerequisites: the Python standard library only.