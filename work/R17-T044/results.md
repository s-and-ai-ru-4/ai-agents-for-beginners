# R17-T044 evidence

Lab: `11-agentic-protocols/applied-labs/r17-t044`

Command: `python3 -m unittest discover -s 11-agentic-protocols/applied-labs/r17-t044 -p "test_*.py"`

| check | result |
|---|---|
| demo: expected equals actual for every fixture | PASS |
| unittest exit code 0 (got 0) | PASS |
| unittest ran a nonzero number of tests (ran 9) | PASS |
| deliberately wrong result makes tests fail (exit 1) | PASS |

## Versions
```
python: 3.14.5
implementation: CPython
platform: macOS-27.2.1-arm64-arm-64bit-Mach-O
test framework: unittest (standard library)
third-party packages: none
```

## Inputs, expected vs actual
```
R17-T044 bounded memory state trace (simulation; nothing is sent to any agent)
inputs: ['A', 'B', 'C', 'D']  capacity: 3
  step 0: add 'A'   evicted None   state ['A']
  step 1: add 'B'   evicted None   state ['A', 'B']
  step 2: add 'C'   evicted None   state ['A', 'B', 'C']
  step 3: add 'D'   evicted 'A'    state ['B', 'C', 'D']
expected final: ['B', 'C', 'D']  actual final: ['B', 'C', 'D']
caller changed its copy; stored memory still ['B', 'C', 'D']
invariant holds: True
all cases agree
```

Overall: PASS
