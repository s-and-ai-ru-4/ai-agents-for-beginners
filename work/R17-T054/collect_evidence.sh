#!/usr/bin/env bash
D=07-planning-design/applied-labs/r17-t054
O=work/R17-T054
mkdir -p $O

{ echo "date: $(date -u)"; python3 --version; git rev-parse HEAD; uname -a; } > $O/tool_versions.txt

python3 $D/example.py > $O/example_run.txt 2>&1

python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_pass.txt 2>&1
echo "exit code: $?" >> $O/tests_pass.txt

R17_T054_BREAK=1 python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_deliberate_fail.txt 2>&1
echo "exit code: $?" >> $O/tests_deliberate_fail.txt

PYTHONPATH=$D python3 - > $O/expected_vs_actual.txt <<'PY'
from example import validate_plan
import test_example as t
for plan, expected in t.ORDER_TABLE:
    actual = validate_plan(plan)
    status = "PASS" if actual == expected else "FAIL"
    print(f"{status} | input={plan!r} | expected={expected!r} | actual={actual!r}")
PY