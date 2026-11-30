# Applied Lab (R17-T059): Agent-Component Routing Evaluation Experiment

## Purpose

This local lab extends Lesson 03 (**AI Agentic Design Principles**) by implementing a deterministic request router with explicit rules, fallback behavior, ambiguity priority, and auditable decision records—and running a controlled evaluation comparing **three configurations** on a fixed 13-case dataset.

In Lesson 03, agents are designed around **Transparency**, **Control**, **Consistency**, and **Embracing uncertainty while establishing trust**. Here, the router demonstrates component boundaries (routing classification vs. simulated downstream handlers) and makes every routing choice inspectable and measurable before adding complexity like LLM classifiers.

> **Local Simulation Disclaimer:** This lab is a bounded Python 3 standard-library mock/simulation. It is **not** an AI model, LLM, or deployed agent, and the percentages below measure deterministic rule matches on a small 13-case local fixture—not real-world AI accuracy or production performance.

## Prerequisites

- Python 3.12+ (standard library only; tested on Python 3.14.7)
- A local checkout of this repository (no API keys, `.env` file, model downloads, GPU, or external services required)

## How the Router Works

`route_request(request_text, config=None, logger=None)` executes five deterministic steps:

1. **Type validation:** Rejects non-string inputs (such as `None` or integers) with `TypeError`.
2. **Normalization:** Strips surrounding whitespace and converts input to lowercase for case-insensitive matching.
3. **Empty/whitespace handling:** Empty or whitespace-only inputs route immediately to `fallback` (`empty_input->fallback`, priority `99`).
4. **Whole-word rule matching:** Checks every configured keyword for `support` and `calculator` using `\b<keyword>\b` regex boundaries so partial words like `helpful`, `recalculate`, or `calculator` do not falsely match.
5. **Ambiguity resolution, logging, and simulated dispatch:** Resolves dual-intent matches using `config.ambiguity_policy`, logs the decision to `r17_t059.router` at `INFO` level, and returns a structured audit record with a `[SIMULATED ...]` stub response.

### Core Routing Rules and Ambiguity Priority

Under the default contract (`strict_priority`):

| Intent | Rule / Match | Handler | Priority |
|---|---|---|---|
| Support | Whole-word `help` (case-insensitive) | `support` | `1` (highest) |
| Calculator | Whole-word `calculate` (case-insensitive) | `calculator` | `2` |
| Unknown / empty / substring | No configured whole-word match | `fallback` | `99` (default) |

- **Ambiguity priority:** When both `support` and `calculator` keywords appear in any order (e.g., `"help me calculate..."` or `"calculate ... and help me"`), `support` (`priority = 1`) always takes precedence over `calculator` (`priority = 2`) under `ambiguity_policy = "priority_support"`.

### Audit Record Structure

Every call to `route_request()` returns a deterministic dictionary containing:

- `config_name`: active configuration identifier
- `input` and `normalized_input`: original and trimmed lowercase strings
- `matched_intents` and `matched_rules`: every intent and keyword rule that fired
- `selected_rule`, `selected_handler`, `priority`, `ambiguity_policy`: final decision metadata
- `ambiguous`: `true` if both `support` and `calculator` matched, otherwise `false`
- `reason`: plain-English explanation of why the handler was chosen
- `simulated` (`true`) and `simulated_response` (`[SIMULATED ...]`)

## Evaluation Experiment

### Fixed Local Dataset (`EVALUATION_DATASET`, 13 cases)

All three configurations are evaluated on the exact same 13 inputs:

| ID | Category | Input | Expected Handler |
|---|---|---|---|
| `normal_help` | normal | `"I need help resetting my password."` | `support` |
| `normal_calculate` | normal | `"Please calculate 25 * 4."` | `calculator` |
| `case_insensitive_help` | case_insensitive | `"HELP! My account is locked."` | `support` |
| `case_insensitive_calculate` | case_insensitive | `"CALCULATE the tax on 100."` | `calculator` |
| `ambiguous_help_first` | ambiguous | `"Can you help me calculate the travel cost?"` | `support` |
| `ambiguous_calculate_first` | ambiguous | `"Calculate the travel cost and help me review it."` | `support` |
| `unknown_weather` | unknown | `"What is the weather forecast today?"` | `fallback` |
| `boundary_substring_helpful` | boundary_whole_word | `"That guide was helpful, thank you."` | `fallback` |
| `boundary_substring_recalculate` | boundary_whole_word | `"We may recalculate using a calculator later."` | `fallback` |
| `boundary_empty_whitespace` | boundary_empty | `"   \n\t"` | `fallback` |
| `paraphrase_assist` | paraphrase | `"Please assist me with my workspace setup."` | `support` |
| `paraphrase_compute` | paraphrase | `"Compute 18 + 24 for the invoice."` | `calculator` |
| `false_positive_polysemy` | boundary_polysemy | `"Does this browser support offline mode?"` | `fallback` |

### Three Controlled Configurations Tested

1. `strict_fallback_on_ambiguity`: Whole-word `help` / `calculate`; routes ambiguous dual-intent requests conservatively to `fallback`.
2. `strict_priority` (default contract): Whole-word `help` / `calculate`; resolves ambiguous dual-intent requests using `support (1) > calculator (2) > fallback (99)`.
3. `expanded_priority`: Expands explicit whole-word keywords (`support`: `help`, `assist`, `support`; `calculator`: `calculate`, `compute`, `sum`) with the same `support (1) > calculator (2)` priority rule.

### Metric Definitions

- `correct_count` / `incorrect_count`: number of dataset items whose `selected_handler` equals `expected_handler`.
- `fixture_correctness_pct`: `(correct_count / 13) * 100` on this local fixture (not real-world accuracy).
- `fallback_count`: total items routed to `fallback`.
- `ambiguous_count`: items where both `support` and `calculator` keywords matched.
- `ambiguous_resolved_to_support`: ambiguous items resolved to `support` by priority.
- `elapsed_ms`: single-pass execution time in milliseconds using `time.perf_counter_ns()` after pre-warming regex patterns.

### Actual Measured Results

Captured directly from `python3 03-agentic-design-patterns/applied-labs/r17-t059/example.py` (`work/R17-T059/actual_experiment_output.json`):

| Configuration | Correct | Incorrect | Fixture Match (%) | Fallback Count | Ambiguous Count | Ambiguous → Support | Elapsed (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `strict_fallback_on_ambiguity` | 9 | 4 | 69.2% | 9 | 2 | 0 | 0.1993 |
| `strict_priority` | 11 | 2 | 84.6% | 7 | 2 | 2 | 0.0955 |
| `expanded_priority` | 12 | 1 | 92.3% | 4 | 2 | 2 | 0.1198 |

*(Note: Sub-millisecond timings over 13 short strings reflect normal single-run CPU jitter and do not imply production throughput.)*

### Observed Trade-Offs

- **Conservative fallback vs. explicit priority (`strict_fallback_on_ambiguity` → `strict_priority`):** Adding a documented priority rule (`support > calculator`) fixes both ambiguous dual-intent cases (`9/13` → `11/13`) without introducing any false positives.
- **Strict keywords vs. expanded keywords (`strict_priority` → `expanded_priority`):** Adding synonyms (`assist`, `compute`, `sum`, `support`) improves coverage on paraphrased requests (`11/13` → `12/13`, reducing fallbacks from `7` to `4`), **but** creates a precision trade-off: the polysemous word `"support"` in `"Does this browser support offline mode?"` falsely triggers `support->support` instead of `fallback`.
- **Takeaway for Lesson 03:** Explicit rules are transparent and auditable, yet keyword expansion quickly runs into natural-language polysemy—showing both why transparent fallback/priority policies help and where simple rule matching hits its ceiling compared to semantic classifiers.

## Exact Commands and Expected Example Output

Run from the repository root:

1. **Run the 3-configuration evaluation experiment:**

   ```bash
   python3 03-agentic-design-patterns/applied-labs/r17-t059/example.py
   ```

2. **Route a single request (example invocation):**

   ```bash
   python3 03-agentic-design-patterns/applied-labs/r17-t059/example.py --input "Can you help me calculate the travel cost?"
   ```

   Expected log (`stderr`):

   ```text
   INFO:r17_t059.router:config=strict_priority rule=help->support handler=support priority=1 ambiguous=True matched=help->support,calculate->calculator
   ```

   Expected decision record (`stdout`):

   ```json
   {
     "config_name": "strict_priority",
     "input": "Can you help me calculate the travel cost?",
     "normalized_input": "can you help me calculate the travel cost?",
     "matched_intents": [
       "support",
       "calculator"
     ],
     "matched_rules": [
       "help->support",
       "calculate->calculator"
     ],
     "selected_rule": "help->support",
     "selected_handler": "support",
     "priority": 1,
     "ambiguity_policy": "priority_support",
     "ambiguous": true,
     "reason": "Ambiguous input matched ['help->support', 'calculate->calculator']; resolved by priority rule support (1) > calculator (2) > fallback (99), selecting 'help->support'.",
     "simulated": true,
     "simulated_response": "[SIMULATED support handler] Support stub accepted request: 'can you help me calculate the travel cost?' (no LLM or live helpdesk invoked)."
   }
   ```

3. **Run the automated test suite:**

   ```bash
   python3 -m unittest discover -s 03-agentic-design-patterns/applied-labs/r17-t059 -p "test_*.py"
   ```

## Limitations

- **Not an AI agent or LLM:** Uses deterministic whole-word regular expressions only; understands neither syntax negation (e.g., `"do not help"`) nor semantics.
- **Simulated handlers:** `support`, `calculator`, and `fallback` return `[SIMULATED ...]` placeholder messages without executing real support tickets or math evaluation.
- **Small fixed fixture:** 13 curated inputs demonstrate specific design trade-offs cleanly, not statistical generalization.
