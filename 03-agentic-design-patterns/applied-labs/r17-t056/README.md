# Applied Lab (R17-T056): Deterministic Agent-Component Routing

## Scope

This bounded local lab extends Lesson 03 (**AI Agentic Design Principles**) by demonstrating how an agentic system routes incoming user requests to named handler components using explicit rules, deterministic ambiguity resolution, fallback handling, and auditable decision records.

It also illustrates a focused **Single Responsibility Principle (SRP)** refactor: starting from a monolithic baseline function (`route_request_baseline`) and extracting one clearly named responsibility (`resolve_routing_rule`) into an independent component while keeping identical outputs and audit logs.

> **Important:** This is an educational local simulation built solely with the Python 3 standard library. It is **not** a real AI agent, does **not** call an LLM or hosted model, and performs **no** network, API, or hardware operations.

## Prerequisites

- Python 3.12+ (standard library only; tested on Python 3.14.7)
- A local checkout of this repository (no API keys, `.env` configuration, GPU, model downloads, or third-party packages required)

## Routing Contract

| Intent Rule | Match Condition | Selected Handler | Priority | Meaning |
|---|---|---|---|---|
| `help->support` | Whole word `help` (`\bhelp\b`, case-insensitive) | `support` | `1` | Highest priority; routes assistance requests to the simulated support handler |
| `calculate->calculator` | Whole word `calculate` (`\bcalculate\b`, case-insensitive) | `calculator` | `2` | Routes calculation requests to the simulated calculator handler |
| `default->fallback` | Neither keyword matches (unknown, substring lookalikes, or empty/whitespace) | `fallback` | `99` | Safe fallback when no known whole-word intent applies |

- **Priority policy:** `help (1) > calculate (2) > fallback (99)`
- **Keyword-order independence:** If both `help` and `calculate` appear as whole words in any order (for example `"help me calculate"` or `"calculate and help"`), `help->support` (`priority = 1`) always wins.
- **Whole-word boundaries:** Substrings such as `helpful`, `recalculate`, or `calculator` do **not** match `help` or `calculate`; they route safely to `fallback`.
- **Audit logging:** Every routing call logs the selected rule, handler, priority, and matched rules to logger `r17_t056.router` at `INFO` level.

## Exact Commands to Run

Run from the repository root:

1. **Run all built-in fixture cases (refactored router, default):**

   ```bash
   python3 03-agentic-design-patterns/applied-labs/r17-t056/example.py
   ```

2. **Run the pre-refactor baseline on all built-in fixtures:**

   ```bash
   python3 03-agentic-design-patterns/applied-labs/r17-t056/example.py --mode baseline
   ```

3. **Verify baseline vs. refactored equivalence (decision records + logs):**

   ```bash
   python3 03-agentic-design-patterns/applied-labs/r17-t056/example.py --mode compare
   ```

4. **Run a single custom request (example invocation):**

   ```bash
   python3 03-agentic-design-patterns/applied-labs/r17-t056/example.py --input "Can you help me calculate the travel budget?"
   ```

5. **Run the automated test suite:**

   ```bash
   python3 -m unittest discover -s 03-agentic-design-patterns/applied-labs/r17-t056 -p "test_*.py"
   ```

## Example Invocation and Output

Command:

```bash
python3 03-agentic-design-patterns/applied-labs/r17-t056/example.py --input "Can you help me calculate the travel budget?"
```

Audit log emitted to `stderr`:

```text
INFO:r17_t056.router:Routing decision: rule=help->support handler=support priority=1 matched=help->support,calculate->calculator
```

Decision record printed to `stdout`:

```json
{
  "input": "Can you help me calculate the travel budget?",
  "normalized_input": "can you help me calculate the travel budget?",
  "matched_intents": [
    "help",
    "calculate"
  ],
  "matched_rules": [
    "help->support",
    "calculate->calculator"
  ],
  "selected_rule": "help->support",
  "selected_handler": "support",
  "priority": 1,
  "priority_policy": "help (1) > calculate (2) > fallback (99)",
  "ambiguous": true,
  "reason": "Ambiguous input matched multiple intents ['help', 'calculate']; resolved using priority policy 'help (1) > calculate (2) > fallback (99)' to select rule 'help->support' and handler 'support'.",
  "simulated": true,
  "simulated_response": "[SIMULATED support handler] Support stub accepted request: 'can you help me calculate the travel budget?' (no live agent or LLM invoked)."
}
```

## Fixture Inputs and Expected Outcomes

The module defines 8 deterministic local fixtures in `DEFAULT_FIXTURES`:

| Fixture ID | Input | Matched Intents | Selected Rule | Selected Handler | Priority | Ambiguous |
|---|---|---|---|---|---|---|
| `help_basic` | `"I need help resetting my workspace configuration."` | `["help"]` | `help->support` | `support` | `1` | `false` |
| `calculate_basic` | `"Please calculate the monthly total for 3 seats."` | `["calculate"]` | `calculate->calculator` | `calculator` | `2` | `false` |
| `ambiguous_help_first` | `"Can you help me calculate the travel budget?"` | `["help", "calculate"]` | `help->support` | `support` | `1` | `true` |
| `ambiguous_calculate_first` | `"Calculate the travel budget and help me check it."` | `["help", "calculate"]` | `help->support` | `support` | `1` | `true` |
| `unknown_general` | `"What is the weather forecast for tomorrow?"` | `[]` | `default->fallback` | `fallback` | `99` | `false` |
| `boundary_substring_helpful` | `"That documentation was helpful, thanks!"` | `[]` | `default->fallback` | `fallback` | `99` | `false` |
| `boundary_substring_recalculate` | `"Let us recalculate the estimate with a calculator."` | `[]` | `default->fallback` | `fallback` | `99` | `false` |
| `boundary_empty_whitespace` | `"   \t\n"` | `[]` | `default->fallback` | `fallback` | `99` | `false` |

In every case, `simulated` is `true` and `simulated_response` is explicitly prefixed with `[SIMULATED support handler]`, `[SIMULATED calculator handler]`, or `[SIMULATED fallback handler]`.

## Design Explanation: How This Demonstrates Lesson 03

1. **Agent/component routing:** Incoming text is inspected and dispatched to one of three focused handler roles (`support`, `calculator`, or `fallback`) rather than relying on one undifferentiated response block.
2. **Explicit routing rules:** Routing behavior is governed by transparent, inspectable whole-word regex rules (`help->support`, `calculate->calculator`, `default->fallback`) instead of opaque heuristics.
3. **Fallback handling:** Unrecognized queries, empty/whitespace input, and partial-word lookalikes (`helpful`, `recalculate`, `calculator`) fail safely into the `fallback` handler instead of misrouting or crashing.
4. **Ambiguous intent resolution:** Lesson 03 notes that ambiguity is a core reality of agentic UX. When multiple intents co-occur, the router detects `ambiguous = true` and resolves the conflict deterministically via `help (1) > calculate (2) > fallback (99)`, independent of keyword order.
5. **Transparency and auditable decisions:** Matching the lesson's **Transparency** and **Embrace uncertainty but establish trust** guidelines (as well as **Structured Output**), every decision returns a structured dictionary recording `input`, `matched_intents`, `matched_rules`, `selected_rule`, `selected_handler`, `priority`, `reason`, and emits a structured `INFO` audit log of the selected rule.
6. **Single Responsibility Principle (SRP) and component boundaries:**
   - **Baseline (`route_request_baseline`):** Combines input validation, rule matching, priority resolution, logging, and simulated handler formatting inside one function.
   - **Refactored (`resolve_routing_rule` + `route_request`):** Extracts **one** clearly named responsibility — `resolve_routing_rule(request_text) -> RoutingRuleDecision` — which performs pure classification and priority resolution without logging or executing handlers. `route_request` handles orchestration (logging + simulated handler dispatch) while preserving identical outputs and logs.

## Limitations and Explicit Simulated/Mock Behavior

Where this local example's simplifications stop:

- **Not a real AI agent or LLM:** There is no language model, prompt execution, semantic understanding, memory, or multi-turn reasoning. Synonyms like `"assist me"` or `"sum 2 and 2"` are not recognized and fall through to `fallback`.
- **Rule-based keyword matching only:** Whole-word regex matching (`\bhelp\b`, `\bcalculate\b`) is brittle compared to trained classifiers or LLM tool selection; it cannot interpret negation (e.g., `"do not help"`) or nuanced context.
- **Simulated handlers:** The `support`, `calculator`, and `fallback` handlers are deterministic string stubs (`simulated: true`) that return `[SIMULATED ...]` messages. No helpdesk ticket is created, no arithmetic expression is evaluated, and no external API or tool is invoked.
- **Static priority policy:** Priority (`help > calculate > fallback`) is hardcoded rather than user-configurable or context-adaptive as envisioned in Lesson 03's long-term **Control** and **Agent (Time)** principles.
- **Local single-process scope:** Audit logs are emitted only to Python's standard `logging` stream rather than a persistent observability store.
