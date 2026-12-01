# Applied Lab R17-T030: Model-Manifest Selection — Scenario Assessment

> **SIMULATION / MOCK (Invented Teaching Fixtures):** This lab uses synthetic model manifest entries (`A` and `B`) with invented RAM and context numbers. It does not download or run any real model, does not require Foundry Local or a GPU/NPU, and makes no claims about real models, hardware, or cloud service behavior.

## How This Illustrates Lesson 17 (and Where Its Simplifications Stop)

Lesson 17 ([Creating Local AI Agents Using Microsoft Foundry Local and Qwen](../../README.md)) explains that local Small Language Models (SLMs) must fit within workstation **RAM** and **context-window** constraints, and that a local runtime picks compatible builds for the available device resources.

- **What this lab illustrates:**
  - Filtering a synthetic model manifest by explicit `ram_gb <= ram_budget_gb` and `max_context >= requested_context` checks.
  - Reporting clear per-model exclusion reasons (`ram_exceeded`, `context_insufficient`) when an entry is rejected.
  - Testing understanding through three applied questions (predict an output, diagnose a failure, choose a boundary policy), each backed by a rationale and executable check.
- **Where its simplifications stop:**
  - Uses static integer thresholds (`ram_gb`, `max_context`) rather than real quantization sizes, KV-cache memory growth, OS overhead, or `foundry-local-sdk` hardware detection.

## Applied Questions, Rationales, and Executable Checks

1. **Q1 (Predict an output):** With `A` (`RAM=4`, `context=2048`) and `B` (`RAM=8`, `context=4096`), what does budget `RAM=6` and requested `context=1024` return?
   - **Answer:** Admitted `['A']`; excluded `['B']` (`ram_exceeded: needs 8GB > budget 6GB`).
   - **Rationale:** `A` satisfies both constraints (`4 <= 6` and `2048 >= 1024`), whereas `B` exceeds the `6GB` RAM budget.
   - **Executable check:** `check_q1_predict_output()` in `example.py`.
2. **Q2 (Diagnose a failure):** Why does budget `RAM=6` and requested `context=3072` admit zero models?
   - **Answer:** `A` fails `context_insufficient` (`max 2048 < requested 3072`) and `B` fails `ram_exceeded` (`needs 8GB > budget 6GB`).
   - **Rationale:** Each entry passes one check and violates the other, leaving no eligible intersection.
   - **Executable check:** `check_q2_diagnose_failure()` in `example.py`.
3. **Q3 (Boundary policy):** What happens at exact equality (`RAM=4`, `context=2048`) versus non-positive constraints (`RAM <= 0` or `context <= 0`)?
   - **Answer:** Exact equality is inclusive (admits `A`), while non-positive inputs raise `ValueError`.
   - **Rationale:** Meeting an exact requirement is valid under the synthetic rule, whereas zero/negative budgets are invalid specifications that should fail loudly.
   - **Executable check:** `check_q3_boundary_policy()` in `example.py`.

## Prerequisites

- Python 3 standard library only (no `foundry-local-sdk`, `openai`, `chromadb`, model downloads, GPU, or network access).

## Exact Invocation

```bash
python3 17-creating-local-ai-agents/applied-labs/r17-t030/example.py
python3 -m unittest discover -s 17-creating-local-ai-agents/applied-labs/r17-t030 -p "test_*.py" -v
```

## Expected Output (`example.py`)

```text
SIMULATION / MOCK — invented local teaching fixtures, no Foundry Local or real model.
[selection:RAM6/ctx1024] admitted=['A'] excluded=[('B', ['ram_exceeded: needs 8GB > budget 6GB'])]
[Q1:predict_output] check_passed=True answer=Admitted: ['A']; Excluded: ['B'] with reason ram_exceeded (8GB > 6GB).
[Q2:diagnose_failure] check_passed=True answer=A fails context_insufficient (max 2048 < 3072) and B fails ram_exceeded (needs 8GB > 6GB).
[Q3:boundary_policy] check_passed=True answer=Exact equality is inclusive (admits A at RAM 4 / context 2048), while non-positive budgets or context requests raise ValueError.
```
