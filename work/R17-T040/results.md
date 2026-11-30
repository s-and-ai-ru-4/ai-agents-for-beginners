# R17-T040 evidence

Lab: `09-metacognition/applied-labs/r17-t040`

Command: `python3 -m unittest discover -s 09-metacognition/applied-labs/r17-t040 -p "test_*.py"`

| check | result |
|---|---|
| demo: expected equals actual for every fixture | PASS |
| unittest exit code 0 (got 0) | PASS |
| unittest ran a nonzero number of tests (ran 13) | PASS |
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
R17-T040 confidence-gated escalation (simulation; values are typed, not model output)
answer if confidence >= 0.8 and evidence >= 2
both thresholds met exactly    confidence=0.8   evidence=2   expected=answer     actual=answer     yes
comfortably above              confidence=0.95  evidence=5   expected=answer     actual=answer     yes
confidence 0.79                confidence=0.79  evidence=2   expected=review     actual=review     yes
one evidence item              confidence=0.9   evidence=1   expected=review     actual=review     yes
no evidence                    confidence=1.0   evidence=0   expected=review     actual=review     yes
both below                     confidence=0.5   evidence=1   expected=review     actual=review     yes
lowest valid confidence        confidence=0.0   evidence=3   expected=review     actual=review     yes
confidence above 1             confidence=1.01  evidence=3   expected=ValueError actual=ValueError yes
confidence below 0             confidence=-0.1  evidence=3   expected=ValueError actual=ValueError yes
confidence given as percent    confidence=80    evidence=3   expected=ValueError actual=ValueError yes
confidence NaN                 confidence=nan   evidence=3   expected=ValueError actual=ValueError yes
negative evidence              confidence=0.9   evidence=-1  expected=ValueError actual=ValueError yes

Q1 predict: A result has confidence 0.95 and one evidence item. What does decide() return?
  answer: review
  check: pass
Q2 diagnose: A teammate wrote `confidence > 0.8`. Which fixture fails, and why?
  answer: 'both thresholds met exactly' (0.8, 2) returns review instead of answer
  check: pass
Q3 boundary policy: Should a computed confidence of 0.7 + 0.1 be answered?
  answer: No: it is 0.7999999999999999 in floating point, so it goes to review. Policy: compare the value as given, without rounding.
  check: pass
all cases agree
```

Overall: PASS
