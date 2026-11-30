#!/usr/bin/env bash
D=06-building-trustworthy-agents/applied-labs/r17-t053
O=work/R17-T053
mkdir -p $O

{ echo "date: $(date -u)"; python3 --version; git rev-parse HEAD; uname -a; } > $O/tool_versions.txt

python3 $D/example.py > $O/example_run.txt 2>&1

python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_pass.txt 2>&1
echo "exit code: $?" >> $O/tests_pass.txt

R17_T053_BREAK=1 python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_deliberate_fail.txt 2>&1
echo "exit code: $?" >> $O/tests_deliberate_fail.txt

PYTHONPATH=$D python3 - > $O/expected_vs_actual.txt <<'PY'
from example import validate
import test_example as t
for action, decision, reason in t.EXPECTED:
    ok, actual_reason = validate(action)
    actual = "allowed" if ok else "rejected"
    status = "PASS" if (actual, actual_reason) == (decision, reason) else "FAIL"
    print(f"{status} | input={action!r} | expected=({decision}, {reason}) | actual=({actual}, {actual_reason})")
PY