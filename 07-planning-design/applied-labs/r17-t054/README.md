Purpose: validate and topologically order a plan, rejecting unknown dependencies (by task ID) and cycles.
How to run: the commands from Step 5.
Fixture and expected output: {"A": [], "B": ["A"], "C": ["B"]} gives ['A', 'B', 'C']; A→B→A gives CycleError; an unknown dependency gives UnknownDependencyError naming the task.
Applied questions: copy the three questions from TestAppliedQuestions (predict, diagnose, boundary policy), each with its answer and rationale, and name the test that checks it (test_q1_predict_output, test_q2_diagnose_failure, test_q3_boundary_policy).
Limits: nothing is executed, only validated and ordered. There are no real agents, tools, models or hardware, and no parallel scheduling.
Prerequisites: the Python standard library only.