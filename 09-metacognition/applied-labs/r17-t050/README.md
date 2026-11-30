Purpose: the thresholds (confidence >= 0.8 and evidence >= 2 answers; 0.79 or one evidence item goes to review; confidence outside 0..1 is rejected).
Concept mapping: a table of each public input and output connected to the lesson concept, copied from CONCEPT_MAP (confidence = uncertainty, evidence_count = evidence sufficiency, action/answer/review = decision threshold and escalation, reason = self-explanation, ConfidenceRangeError = input validation).
How to run: the commands from Step 5.
Fixture and expected output: the six lines from EXPECTED_LINES.
Limits: a simulation only. Confidence and evidence counts are plain inputs, with no model, network, hardware or cloud service. A confidence number is not a calibrated probability and an evidence count says nothing about evidence quality. No claim about real model performance.
Prerequisites: the Python standard library only.