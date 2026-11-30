#!/usr/bin/env bash
D=02-explore-agentic-frameworks/applied-labs/r17-t052
O=work/R17-T052
mkdir -p $O

{ echo "date: $(date -u)"; python3 --version; git rev-parse HEAD; uname -a; } > $O/tool_versions.txt

python3 $D/example.py > $O/example_run.txt 2>&1

python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_pass.txt 2>&1
echo "exit code: $?" >> $O/tests_pass.txt

R17_T052_BREAK=1 python3 -m unittest discover -s $D -p "test_*.py" -v > $O/tests_deliberate_fail.txt 2>&1
echo "exit code: $?" >> $O/tests_deliberate_fail.txt

PYTHONPATH=$D python3 - > $O/expected_vs_actual.txt <<'PY'
import example, test_example as t
for text, handler, rule, out in t.EXPECTED:
    d, actual = example.handle(text)
    ok = (d.handler, d.chosen_rule, actual) == (handler, rule, out)
    print(f"{'PASS' if ok else 'FAIL'} | input={text!r} | expected=({handler}, {rule}, {out!r}) | actual=({d.handler}, {d.chosen_rule}, {actual!r})")
PY