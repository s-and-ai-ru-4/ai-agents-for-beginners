# Applied lab R17-T043: intent routing with an offline service adapter

Lesson: [AI Agentic Design Principles](../../README.md)

> **Simulation only.** Intent detection uses a local keyword adapter. No model,
> language-understanding service or network call is used.

## What this shows

The lesson's core principle is to *embrace uncertainty but establish trust*.
Its guidelines ask for **transparency** (show how the agent works and what it
did before) and **control** (let people change how the agent behaves). This
lab applies those ideas to one small agent component: a router.

| Request | Detected intents | Chosen rule | Handler |
|---|---|---|---|
| `I need help with my booking` | `help` | `help` | `support` |
| `please calculate 2 + 3` | `calculate` | `calculate` | `calculator` |
| `what is the weather in Paris` | none | none | `fallback` |
| `help me calculate my refund` | `help`, `calculate` | `help` (priority) | `support` |
| empty string | none | none | `fallback` |

- **Uncertainty:** an unknown intent, an empty request or a failing detector
  goes to `fallback`. The agent never guesses a handler.
- **Transparency:** each call adds a `Decision` record to `Router.audit_log`.
  The record holds the detected intents, every matching rule, the chosen rule
  and the reason.
- **Control:** priority is the order of `RULES` (`help` before `calculate`).
  Passing a different order changes the choice, and a test checks this.

## Offline service adapter

The external dependency is intent detection. In production this would be an
LLM or a language-understanding service. In this lab it is one callable:

```python
IntentDetector = Callable[[str], list[str]]
router = Router(detect=keyword_detector)   # deterministic local adapter (default)
router = Router(detect=my_service_adapter) # a real adapter would plug in here
```

The tests replace the detector with a fixed one, a failing one that raises
`TimeoutError`, and one that returns an unknown intent.

**What this mock does not establish:** the real service's accuracy on
free-form or multilingual text, its latency, timeouts, retries, rate limits,
authentication, cost, confidence scores or non-deterministic output. Testing
those needs the real service and its own credentials. They are not part of
this task.

## Run it

Prerequisites: Python 3.9 or later. Standard library only.

From the repository root:

```bash
python3 03-agentic-design-patterns/applied-labs/r17-t043/example.py
python3 -m unittest discover -s 03-agentic-design-patterns/applied-labs/r17-t043 -p "test_*.py"
```

The first command prints expected vs actual for each fixture and ends with
`audit log entries: 5` and `all cases agree`. The test run reports
`Ran 14 tests` and `OK`. It exits non-zero if any assertion fails.

## Where the simplification stops

- Keywords stand in for language understanding. "I can't calculate anything,
  help!" works, but paraphrases with no keyword go to `fallback`.
- Handlers return strings. They do not contact a person or run a calculator.
- The audit log is in memory and is lost when the process ends.
