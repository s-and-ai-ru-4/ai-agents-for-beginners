# R17-T042 evidence

Lab: `08-multi-agent/applied-labs/r17-t042`

Command: `python3 -m unittest discover -s 08-multi-agent/applied-labs/r17-t042 -p "test_*.py"`

| check | result |
|---|---|
| demo: expected equals actual for every fixture | PASS |
| unittest exit code 0 (got 0) | PASS |
| unittest ran a nonzero number of tests (ran 10) | PASS |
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
R17-T042 dependency-plan validation (simulation; no agents are run)
case                       expected                                   direct                                     reference                                  ok
linear A<-B<-C             ['A', 'B', 'C']                            ['A', 'B', 'C']                            ['A', 'B', 'C']                            yes
same plan, keys shuffled   ['A', 'B', 'C']                            ['A', 'B', 'C']                            ['A', 'B', 'C']                            yes
diamond                    ['A', 'B', 'C', 'D']                       ['A', 'B', 'C', 'D']                       ['A', 'B', 'C', 'D']                       yes
empty plan                 []                                         []                                         []                                         yes
single task                ['A']                                      ['A']                                      ['A']                                      yes
cycle A->B->A              ('CycleError', ['A', 'B'])                 ('CycleError', ['A', 'B'])                 ('CycleError', ['A', 'B'])                 yes
self dependency            ('CycleError', ['A'])                      ('CycleError', ['A'])                      ('CycleError', ['A'])                      yes
unknown dependency         ('UnknownDependencyError', {'B': ['Z']})   ('UnknownDependencyError', {'B': ['Z']})   ('UnknownDependencyError', {'B': ['Z']})   yes
all cases agree
```

Overall: PASS
