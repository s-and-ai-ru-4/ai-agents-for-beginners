#!/usr/bin/env bash
D=09-metacognition/applied-labs/r17-t055
O=work/R17-T055
mkdir -p $O

{ echo "date: $(date -u)"; python3 --version; git rev-parse HEAD; uname -a; } > $O/tool_versions.txt

python3 $D/example.py > $O/example_run.txt 2>&1

python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_pass.txt 2>&1
echo "exit code: $?" >> $O/tests_pass.txt

R17_T055_BREAK=1 python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_deliberate_fail.txt 2>&1
echo "exit code: $?" >> $O/tests_deliberate_fail.txt

PYTHONPATH=$D python3 - > $O/expected_vs_actual.txt <<'PY'
from example import decide
import test_example as t
for confidence, evidence, action, reason in t.TABLE:
    d = decide(confidence, evidence)
    status = "PASS" if (d.action, d.reason) == (action, reason) else "FAIL"
    print(f"{status} | input=(confidence={confidence}, evidence={evidence}) | expected=({action}, {reason}) | actual=({d.action}, {d.reason})")
PY