# Evidence-verification rate is the headline metric; the golden set is small and secondary

PRD-001 §9.1 made risk-label micro-F1 against a 150-document hand-labelled golden set the P2 exit gate. That gate costs roughly 20 hours of manual labelling and is the step most likely to be deferred until it kills the timeline. We invert the emphasis: the headline metric becomes **evidence-verification rate** — automatic, objective, zero human hours — supported by a 60-document golden set (~8 hours) giving risk-label F1 with honestly wide confidence intervals.

## Considered options

The full 150-document set gives tighter intervals and a defensible 0.75 F1 target, and remains the right answer if the project were commercial. LLM-as-judge was rejected as a *replacement* for human labels: it measures agreement with a frontier model rather than correctness, and "my evaluation was another LLM" is a weak answer under questioning. Dropping F1 entirely was rejected because evidence verification proves only that the model does not fabricate quotes — not that it classifies risk correctly. The two metrics catch different failure modes and neither substitutes for the other.

## Consequences

- F1 is reported with explicit confidence intervals reflecting n=60. Any claim must be stated as such.
- The evidence-verification gate is enforced in CI; the F1 gate is advisory at this sample size.
- The review queue remains the path to growing the golden set past 60 without a second labelling sprint.
- Resume bullets lead with the verification rate, not F1.
