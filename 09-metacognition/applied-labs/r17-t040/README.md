# Applied lab R17-T040: confidence-gated escalation

Lesson: [Metacognition in AI Agents](../../README.md)

> **Simulation only.** Confidence and evidence values are typed into the
> fixture. No model produces them, so this lab says nothing about how well any
> model's confidence is calibrated.

## What this shows

The lesson describes metacognition as an agent monitoring and regulating its
own work, including **error correction** and **transparency** about its
reasoning. A small, concrete form of this is a self-check before answering:
"Am I confident enough, and do I have enough evidence?" If not, the agent
escalates to a person instead of answering.

| Confidence | Evidence | Result |
|---|---|---|
| `0.8` | `2` | `answer` (both thresholds are inclusive) |
| `0.79` | `2` | `review` |
| `0.9` | `1` | `review` |
| `1.01`, `-0.1`, `80`, `NaN` | any | rejected with `ValueError` |

`decide()` also returns the reasons, for example
`("confidence 0.79 < 0.8",)`, so the escalation can be explained.

## Three applied questions

Each answer has an executable check in `test_example.py`
(class `AppliedQuestions`). `example.py` runs the same checks.

**Q1 – Predict an output.** A result has confidence `0.95` and one evidence
item. What does `decide()` return?
*Answer:* `review`. *Rationale:* both thresholds must hold, and high
confidence does not make up for missing evidence.
*Check:* `test_q1_predict_output`.

**Q2 – Diagnose a failure.** A teammate wrote `confidence > 0.8`. Which
fixture fails?
*Answer:* only "both thresholds met exactly" (`0.8, 2`), which returns
`review` instead of `answer`. *Rationale:* a strict `>` excludes the boundary
value itself. Every other fixture gives the same result with either operator,
so you need a test at exactly `0.8`.
*Check:* `test_q2_diagnose_strict_comparison_bug`.

**Q3 – Choose a boundary policy.** Should a computed confidence of
`0.7 + 0.1` be answered?
*Answer:* No. In floating point it is `0.7999999999999999`, so it goes to
`review`. The policy is to compare the value as given, without rounding.
*Rationale:* rounding inside the gate would quietly lower the threshold.
Sending a value just below 0.8 to review is the safe failure, because a person
checks it. If a system wants `0.7 + 0.1` to count as `0.8`, it should round
where it computes the confidence and document that choice.
*Check:* `test_q3_boundary_policy_no_rounding`.

## Run it

Prerequisites: Python 3.9 or later. Standard library only.

From the repository root:

```bash
python3 09-metacognition/applied-labs/r17-t040/example.py
python3 -m unittest discover -s 09-metacognition/applied-labs/r17-t040 -p "test_*.py"
```

The first command prints every fixture row with expected and actual values,
then the three questions with `check: pass`, and ends with `all cases agree`.
The test run reports `Ran 13 tests` and `OK`. It exits non-zero if any
assertion fails.

## Where the simplification stops

- Real model confidence is often poorly calibrated. A 0.8 from a model does
  not mean the model is right 80% of the time, and this lab does not test that.
- Counting evidence items ignores their quality and whether they agree.
- `review` is only a label. No person is notified and no queue exists.
