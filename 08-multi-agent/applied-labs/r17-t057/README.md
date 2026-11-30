# Applied Lab (R17-T057): Multi-Agent Dependency-Plan Validation

## Objective

This bounded local lab extends Lesson 08 (**Multi-agent design patterns**) by showing how to validate a multi-agent task dependency graph and compute a deterministic execution order **before** any specialized agent runs.

> **Simulation Disclaimer:** This is a local Python 3 standard-library dependency-plan validation demonstration, **not** a real multi-agent execution system. Agent labels such as `FlightSearchAgent (simulated)` are local fixture metadata only; no LLM, API key, model download, GPU, or external service is invoked.

## Prerequisites

- Python 3.12+ (standard library only; tested on Python 3.14.7)
- A local checkout of this repository (no `.env` file, credentials, third-party packages, or external hardware needed)

## Concept Explanation: Fitting Lesson 08

In Lesson 08, complex workflows (such as trip booking or customer refund processing) split work across specialized agents wired into a directed workflow graph:

- **Coordination Mechanisms:** Downstream agents depend on upstream outputs (for example, `HotelBookingAgent` needs confirmed dates from `FlightSearchAgent` before booking a hotel).
- **Pre-execution Visibility & Fault Tolerance:** Checking a plan before starting agents catches broken hand-offs early—missing prerequisite tasks, duplicate task definitions, and circular dependencies—instead of discovering deadlocks mid-workflow.
- **Deterministic Ordering:** Computing a topological execution order guarantees a reproducible hand-off sequence across runs.

## Explanation of Dependency Ordering (Worked Walkthrough)

`build_execution_plan(raw_tasks)` runs four explicit stages:

1. **Structural normalization & duplicate check (`_normalize_tasks`):** Confirms the plan is a valid sequence of task definitions with non-empty string IDs, rejects duplicate task IDs (e.g., two `"A"` tasks), and validates `depends_on` lists.
2. **Missing-dependency validation (`_validate_dependencies_exist`):** Runs **before** ordering. Every dependency ID in `depends_on` must match a defined task ID in the plan; otherwise it raises `PlanValidationError` naming both the dependent task and the unknown dependency.
3. **Deterministic topological sort (`build_execution_plan`):** Uses **Kahn's algorithm** with a min-heap (`heapq`):
   - Compute `in_degree` (number of prerequisite tasks) for every task.
   - Push all tasks with `in_degree == 0` into a min-heap so that whenever multiple tasks are ready at the same time, they are scheduled deterministically in alphabetical `task_id` order.
   - Repeatedly pop the smallest ready `task_id`, append it to `execution_order`, and decrement `in_degree` for each task that depends on it (pushing newly unblocked tasks onto the heap).
4. **Cycle detection (`_find_cycle_path`):** If fewer than `len(task_map)` tasks are scheduled when the heap empties, at least one dependency cycle prevented remaining tasks from reaching `in_degree == 0`. A deterministic 3-color DFS finds and reports the exact cycle path (for example `A -> B -> A`).

## Input Examples and Expected Outputs

### 1. Valid Plan (`A -> B -> C`)

**Input (`valid_chain`):**
- Task `A` (`FlightSearchAgent (simulated)`): `depends_on: []`
- Task `B` (`HotelBookingAgent (simulated)`): `depends_on: ["A"]`
- Task `C` (`ItineraryAuditAgent (simulated)`): `depends_on: ["B"]`

Step-by-step trace:
- `in_degree`: `A=0`, `B=1`, `C=1` → ready heap starts with `["A"]`.
- Pop `"A"` → `execution_order = ["A"]`, `in_degree["B"]` drops to `0` → push `"B"`.
- Pop `"B"` → `execution_order = ["A", "B"]`, `in_degree["C"]` drops to `0` → push `"C"`.
- Pop `"C"` → `execution_order = ["A", "B", "C"]` (`A -> B -> C`).

**Command:**

```bash
python3 08-multi-agent/applied-labs/r17-t057/example.py --fixture valid_chain
```

**Expected Output (`stdout`, exit code `0`):**

```json
{
  "valid": true,
  "task_count": 3,
  "execution_order": [
    "A",
    "B",
    "C"
  ],
  "formatted_order": "A -> B -> C",
  "dependency_edges": [
    [
      "A",
      "B"
    ],
    [
      "B",
      "C"
    ]
  ],
  "steps": [
    {
      "step": 1,
      "task_id": "A",
      "agent": "FlightSearchAgent (simulated)",
      "depends_on": []
    },
    {
      "step": 2,
      "task_id": "B",
      "agent": "HotelBookingAgent (simulated)",
      "depends_on": [
        "A"
      ]
    },
    {
      "step": 3,
      "task_id": "C",
      "agent": "ItineraryAuditAgent (simulated)",
      "depends_on": [
        "B"
      ]
    }
  ],
  "tie_break_rule": "alphabetical task_id via min-heap",
  "simulated": true,
  "simulation_note": "Local deterministic dependency-plan validation only; no live agents, LLMs, or external services were executed."
}
```

### 2. Cycle Example (`A <-> B`)

**Input (`cycle`):**
- Task `A`: `depends_on: ["B"]`
- Task `B`: `depends_on: ["A"]`

**Command:**

```bash
python3 08-multi-agent/applied-labs/r17-t057/example.py --fixture cycle
```

**Expected Output (`stderr`, exit code `1`):**

```json
{
  "valid": false,
  "error_type": "cycle_detected",
  "message": "Cycle detected in dependency plan: A -> B -> A. Tasks in a cycle cannot be ordered for execution.",
  "details": {
    "cycle": [
      "A",
      "B",
      "A"
    ],
    "blocked_tasks": [
      "A",
      "B"
    ]
  },
  "simulated": true
}
```

### 3. Missing Dependency Example (`B` depends on unknown `X`)

**Input (`missing_dependency`):**
- Task `A`: `depends_on: []`
- Task `B`: `depends_on: ["X"]` (where `X` does not exist)

**Command:**

```bash
python3 08-multi-agent/applied-labs/r17-t057/example.py --fixture missing_dependency
```

**Expected Output (`stderr`, exit code `1`):**

```json
{
  "valid": false,
  "error_type": "missing_dependency",
  "message": "Missing dependency detected: task 'B' depends on unknown task 'X' (not defined in plan).",
  "details": {
    "missing_dependencies": [
      {
        "task_id": "B",
        "missing_dependency": "X"
      }
    ]
  },
  "simulated": true
}
```

### 4. Additional Supported Fixtures

- `independent` (`C`, `A`, `B` with no dependencies) → deterministic order `["A", "B", "C"]`
- `diamond` (`A -> {B, C} -> D`, multiple dependencies) → `["A", "B", "C", "D"]`
- `empty` (`[]`) → `valid: true`, `execution_order: []`, `formatted_order: "(empty)"`
- `duplicate_id` (two `"A"` entries) → rejected with `error_type: "duplicate_task_id"`

## Exact Commands to Run

Run from the repository root:

1. **Run the combined core demo (`valid_chain`, `cycle`, `missing_dependency`):**

   ```bash
   python3 08-multi-agent/applied-labs/r17-t057/example.py
   ```

2. **Validate individual fixtures:**

   ```bash
   python3 08-multi-agent/applied-labs/r17-t057/example.py --fixture valid_chain
   python3 08-multi-agent/applied-labs/r17-t057/example.py --fixture cycle
   python3 08-multi-agent/applied-labs/r17-t057/example.py --fixture missing_dependency
   ```

3. **Validate an inline JSON plan:**

   ```bash
   python3 08-multi-agent/applied-labs/r17-t057/example.py --plan-json '[{"id": "A", "depends_on": []}, {"id": "B", "depends_on": ["A"]}, {"id": "C", "depends_on": ["B"]}]'
   ```

4. **Run the automated test suite:**

   ```bash
   python3 -m unittest discover -s 08-multi-agent/applied-labs/r17-t057 -p "test_*.py"
   ```

## Limitations and Simulation Disclaimer

Where this local example's simplifications stop:

- **Not a live multi-agent orchestrator:** `example.py` validates static dependency structure and produces an execution sequence; it does not dispatch prompts, pass messages between agents, or invoke tools.
- **Static upfront graph only:** Real multi-agent systems (such as `WorkflowBuilder` or dynamic planner agents) may add sub-tasks at runtime, run independent tasks concurrently, or handle retries and timeouts when an agent fails.
- **Alphabetical tie-breaking:** When multiple independent tasks are ready simultaneously, this validator uses alphabetical `task_id` order (`heapq`) for reproducibility rather than cost, priority, or latency scheduling.
- **No external services or credentials:** Built purely with the Python standard library using local fixtures.
