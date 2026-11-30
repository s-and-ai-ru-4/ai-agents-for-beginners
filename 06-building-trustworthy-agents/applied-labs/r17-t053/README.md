Purpose: the allowlist policy and the validation order (tool allowed, then required args, then types and path).
How to run: the commands from Step 5.
Fixture and expected output: the 3-action FIXTURE and its three decisions (allowed, tool_not_allowed:delete, missing_required_arg:path), with the printed trace.
Invariant: the final output is determined by the trace, and executed + rejected = proposed.
Limits: the executor is a stub, no real file access, no model, and no claim about real hardware, cloud behavior or model performance.
Prerequisites: the Python standard library only.