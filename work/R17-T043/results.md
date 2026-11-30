# R17-T043 evidence

Lab: `03-agentic-design-patterns/applied-labs/r17-t043`

Command: `python3 -m unittest discover -s 03-agentic-design-patterns/applied-labs/r17-t043 -p "test_*.py"`

| check | result |
|---|---|
| demo: expected equals actual for every fixture | PASS |
| unittest exit code 0 (got 0) | PASS |
| unittest ran a nonzero number of tests (ran 14) | PASS |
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
R17-T043 intent routing (simulation; local keyword adapter, no real service)
'I need help with my booking'      expected=support    actual=support    rule=help      yes  (single rule matched)
'please calculate 2 + 3'           expected=calculator actual=calculator rule=calculate yes  (single rule matched)
'what is the weather in Paris'     expected=fallback   actual=fallback   rule=None      yes  (no rule for detected intents [])
'help me calculate my refund'      expected=support    actual=support    rule=help      yes  (ambiguous ['help', 'calculate']; priority picks 'help')
''                                 expected=fallback   actual=fallback   rule=None      yes  (no rule for detected intents [])
audit log entries: 5
all cases agree
```

Overall: PASS
