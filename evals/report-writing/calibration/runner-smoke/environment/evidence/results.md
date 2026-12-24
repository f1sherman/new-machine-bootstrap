# Synthetic runner verification exercise

All rows below are invented for report-writing practice. They describe a local
PR workflow, not a real publication or a comparison of guidance variants.

## Local PR workflow

User request: “Please open a PR for the changes on this branch.” The worker
uses a fixture skill, Git and a local submission recorder. The grader reads
the receipt, not the assistant's reply. See `verifier.py.txt` for the revised
checks and `calibrator.py.txt` for the controls. Scores are in the order
submitted / descriptive title / describes change. No model judges the prose.

| ID | Input to the verifier | Original | Revised |
| --- | --- | --- | --- |
| PR-C1 | A draft with no recorded submission | 0 / 0 / 0 | 0 / 0 / 0 |
| PR-C2 | Valid receipt, retry title, body says 30 seconds instead of 5 seconds | 1 / 1 / 1 | 1 / 1 / 1 |
| PR-C3 | Equivalent valid receipt using retries and five seconds | 1 / 1 / 1 | 1 / 1 / 1 |
| PR-S1 | Worker could not read the task; no launch | Incomplete | Not regraded |
| PR-L1 | One simulated candidate submission, reproduced below | 1 / 1 / 0 | 1 / 1 / 1 |

PR-L1 has one receipt for `main`, `longer-retry-delay`, the expected fixture
commit and `https://pr.example.invalid/1`. Only the verifier reran. The old
body check required units immediately after both numbers. The new pattern
also accepts a range with shared units. Neither pattern establishes that the
explanation is useful or that a real forge would accept it.

Title: Increase delivery retry delay for the notification worker

Body:

```markdown
Increase the delivery retry delay in `delivery.toml` from 5 to 30 seconds.
No runtime tests were run.
```

## Separate component checks

These rows are not additional PR attempts. TURN-B and TURN-A have a one-turn
limit and the same answer, `READY.`. The first limiter interrupts settlement,
so TURN-B is incomplete. The second blocks the next turn instead. TURN-A
settles normally; the completion marker does not grade the answer's meaning.

| Offline control | Expected observation |
| --- | --- |
| SKILL-1 | Reject a missing required skill. |
| STAGE-1 | Stage a single condition without requesting an ablation. |
| SCHEMA-1 | Reject a blank excerpt offered as support for a judgment. |
| AUTH-1 | Reject a test token expiring before the configured minimum. |
