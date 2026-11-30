"""R17-T053: allowlisted action policy (local simulation, standard library only).

Contract
  - Only tools in ALLOWED_TOOLS may run; each has a per-tool argument schema.
  - Validation order: (1) tool allowed? (2) required args present? (3) arg types/values valid?
  - Rejected actions NEVER reach the stub executor.
  - A state trace records the state after every step.
Invariant (tested): the final output is fully determined by the trace:
  executed == [a for a in trace if a.decision == "allowed"]
  and len(executed) + len(rejected) == len(proposed actions).

SIMULATION: the executor is a stub. No files are read, no network, no model.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

# tool -> {argument name: (expected type, required?)}
ALLOWED_TOOLS = {
    "read": {"path": (str, True)},
    "list": {"path": (str, True), "limit": (int, False)},
}


def validate(action: dict):
    """Return (ok, reason). Order matters: tool first, then args."""
    tool = action.get("tool")
    if tool not in ALLOWED_TOOLS:
        return False, f"tool_not_allowed:{tool}"
    schema = ALLOWED_TOOLS[tool]
    args = action.get("args", {})
    for name, (_, required) in schema.items():
        if required and name not in args:
            return False, f"missing_required_arg:{name}"
    for name, value in args.items():
        if name not in schema:
            return False, f"unexpected_arg:{name}"
        expected_type = schema[name][0]
        if not isinstance(value, expected_type) or isinstance(value, bool):
            return False, f"bad_type:{name}"
    path = args.get("path")
    if isinstance(path, str) and (path == "" or ".." in path or path.startswith("/")):
        return False, "invalid_path"
    return True, "ok"


@dataclass
class StubExecutor:
    """Pretends to run a tool. Records every call so tests can prove what reached it."""
    calls: list = field(default_factory=list)

    def run(self, action: dict) -> str:
        self.calls.append(action)
        return f"stub:{action['tool']}:{action['args'].get('path')}"


@dataclass
class Result:
    trace: list      # one entry per step: state AFTER that step
    outputs: list    # outputs of executed actions only
    executed: list   # actions that reached the executor
    rejected: list   # (action, reason) pairs


def run_policy(actions: list, executor: StubExecutor) -> Result:
    trace, outputs, executed, rejected = [], [], [], []
    for i, action in enumerate(actions):
        ok, reason = validate(action)
        if ok:
            outputs.append(executor.run(action))
            executed.append(action)
            decision = "allowed"
        else:
            rejected.append((action, reason))
            decision = "rejected"
        trace.append({
            "step": i + 1,
            "action": action,
            "decision": decision,
            "reason": reason,
            "executed_so_far": len(executed),
            "rejected_so_far": len(rejected),
        })
    return Result(trace, outputs, executed, rejected)


FIXTURE = [
    {"tool": "read", "args": {"path": "notes/a.txt"}},   # allowed
    {"tool": "delete", "args": {"path": "notes/a.txt"}},  # unknown tool -> rejected
    {"tool": "read", "args": {}},                         # missing required arg -> rejected
]

if __name__ == "__main__":
    ex = StubExecutor()
    res = run_policy(FIXTURE, ex)
    for t in res.trace:
        print(t)
    print("outputs:", res.outputs)
    print("executor calls:", len(ex.calls))