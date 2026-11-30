# R17-T039 evidence

Lab: `13-agent-memory/applied-labs/r17-t039`

Command: `python3 -m unittest discover -s 13-agent-memory/applied-labs/r17-t039 -p "test_*.py"`

| check | result |
|---|---|
| demo: expected equals actual for every fixture | PASS |
| unittest exit code 0 (got 0) | PASS |
| unittest ran a nonzero number of tests (ran 15) | PASS |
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
R17-T039 bounded conversation memory (simulation; in-process list only)
capacity = 3; eviction only when a record arrives and memory is full
smallest valid  nothing added                     in=[]                                     expected=[]                 actual=[]                 yes
smallest valid  one record                        in=['A']                                  expected=['A']              actual=['A']              yes
boundary        exactly capacity (3)              in=['A', 'B', 'C']                        expected=['A', 'B', 'C']    actual=['A', 'B', 'C']    yes
boundary        capacity + 1 (4): contract case   in=['A', 'B', 'C', 'D']                   expected=['B', 'C', 'D']    actual=['B', 'C', 'D']    yes
boundary        duplicates count as records       in=['A', 'A', 'A', 'A']                   expected=['A', 'A', 'A']    actual=['A', 'A', 'A']    yes
normal          many records                      in=['A', 'B', 'C', 'D', 'E', 'F', 'G']    expected=['E', 'F', 'G']    actual=['E', 'F', 'G']    yes
invalid         None record                       in=[None]                                 expected=TypeError          actual=TypeError          yes
invalid         empty record                      in=['']                                   expected=ValueError         actual=ValueError         yes
invalid         blank record                      in=['   ']                                expected=ValueError         actual=ValueError         yes
caller appended to its copy; stored memory still ['B', 'C', 'D']
all cases agree
```

Overall: PASS
