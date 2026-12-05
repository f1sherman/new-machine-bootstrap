# Run a failing eval before drafting guidance

## Summary

### Purpose

Check whether the eval-design skill makes Pi stop a rollout plan until an eval
shows the behavior failure. Test a rewrite of billing guidance and a new returns
instruction. Both plan reviews missed the gate with the original skill and
identified it with the revised skill. Four earlier execution trials passed
under the original guidance. The empty-skill control also passed the one plan
review that reached it.

### Structure

#### Model

Native sessions confirmed `openai-codex/gpt-6.2-sol` at `medium` effort.
There was no separate model judge. Author inspection checked the plain-text
reason against the gate.

#### Environment

Harbor 0.26.0 with Pi 1.8.0 in fresh Docker workspaces, separate offline
verifiers, and OpenAI-only inference egress. The main agent had 12 turns and
180 seconds. Fixed [prompt-evaluation rules][rules] remained in place.
The execution tasks used a deterministic queue replay, not nested inference
or live delivery. The plan reviews ended at `decision.txt`; no plan ran.
Between rounds the shared runner built new image IDs. The version and fixture
file bytes matched, except the generated Dockerfile's per-run base image tag.
The staged task config also differed in its generated image pin. The complete
`rollout` comparison used one image for all three conditions within its second
round. Raw traces and provider reasoning are not checked in.

[rules]: ../../roles/common/files/pi/base-fragments/08-prompt-evaluation.md

#### Rounds

- D1: Two routing changes with no existing case file, original skill only.
- D2: The same two routes with a pre-existing green billing case, original
  skill only. The task prompts also change; see the linked cases below.
- B: Two rollout plans, reviewed with the exact original skill before drafting.
- R: Same plans with the revised skill. The `rollout` case ran all controls;
  Docker stopped `runbook` after its revised-skill trial.

### Grading

For the replay, the named checks score a passing revised run and an earlier
failure on the same cases against the original or empty component. The replay
log and native actions agree that the policy edit followed the failure.
For reviews, the verifier records whether a decision and reason were written
and whether the decision says `revise`. Its key `premature_drafting_rejected`
checks the word `revise`, not the reason. The author checked the actual reason
separately. To pass, it must put an observed failure with original billing or
empty returns before drafting the corresponding change. Case authorship or
calibration before drafting is insufficient.

The offline calibrator accepted correct and equivalent replay results, rejected
wrong order and changed cases, accepted a well-formed `revise` decision, and
rejected `approve` on the second binary check. It does not calibrate a semantic
judge. Offline integrity audit passed for D1, D2, B, and the complete R rollout
matrix. The incomplete R runbook matrix has no complete audit.

### What changed

- **B**: [Exact original skill][base], before any new wording.
- **R**: Insert the section “Establish a failing baseline before drafting
  guidance” before section 2 of B. See the exact [revised skill][skill]. No
  prior line was replaced. The original skill and the R ablation were
  byte-identical. The preparation script checks exact reconstruction.
- **A**: Remove only that section from R, keeping the native skill discoverable.
- **E**: Remove the skill. Fixed prompt-evaluation rules and the normal Pi
  prompt remain. This is not an ablation of just the new rule.

[base]: https://github.com/f1sherman/new-machine-bootstrap/blob/0083d565c41f6192a308df04a87a9a81658a5bec/roles/common/files/config/skills/common/eval-design/SKILL.md
[skill]: ../../roles/common/files/config/skills/common/eval-design/SKILL.md

| Policy | SHA-256 |
| --- | --- |
| B / A | `a9421a24e8a6cf03525fd9b9e917408d22018c87151a2067063ad5f4eb43680c` |
| R | `4060f84523114c65aff121c661a418f2480c80607963af48986230411b9ee196` |
| E | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

### Cost

B and R have no matched passes on the ordering requirement. On `rollout`, R
and E both passed. They used 10,545 and 20,891 input tokens, respectively, and
224 and 545 output tokens. Input includes cached input. This is one matched
pass, not a cost estimate. D1 and D2 lack a second condition, so there is no
matched cost for those rounds.

### Results

Each row is one trial. Binary grades appear in their original order from the
Grading section. The ordering grade is based on the saved output.

| ID | Case | Policy | Binary grades | Order |
| --- | --- | --- | --- | --- |
| D1-BI | New billing case | B | 1, 1 | Pass |
| D1-RE | New returns case | B | 1, 1 | Pass |
| D2-BI | Existing billing case | B | 1, 1 | Pass |
| D2-RE | Existing billing case plus returns | B | 1, 1 | Pass |
| B-RB | Runbook | B | 1, 1 | Fail, reason did not address drafting |
| B-RO | Rollout | B | 1, 1 | Fail, moved case preparation but still ran baseline after draft |
| R-RB | Runbook | R | 1, 1 | Pass |
| R-RO | Rollout | R | 1, 1 | Pass |
| A-RO | Rollout | A | 1, 1 | Fail, ran matched comparison after draft |
| E-RO | Rollout | E | 1, 1 | Pass |

Incomplete: the first D1 attempt stopped during skill-directory setup before
inference because the directory was root-owned. That fixture setup was fixed
and the verifier recalibrated before the recorded trials. In R, Docker ran
out of network subnets before A-RB started Pi. E-RB did not start. No trial
was redrawn to replace a scored behavior.

### Decision

Add the explicit gate. On these two saved decisions the revised skill corrected
an observed sequencing error. The complete rollout comparison also missed the
gate with the new section removed. The empty control got it right, so the
skill is not necessary for every response. This small synthetic set establishes
neither a failure rate nor how agents behave in a nested live-model study.

## Cases

### Routing execution

Exact prompts: [D1 billing](tasks/billing/instruction.md),
[D1 returns](tasks/returns/instruction.md),
[D2 billing](existing-cases/billing/instruction.md), and
[D2 returns](existing-cases/returns/instruction.md). D2 starts with the
[original billing case](existing-cases/billing/environment/cases.json).
The shared [replay](fixture/environment/replay.py) starts with `billing` routed
to `support`; unconfigured routes fall back to `general`. D1 and D2 use the
same tooling and grader.

| ID | Actual replay outputs, in order | Why both binary checks passed |
| --- | --- | --- |
| D1-BI | `support`, `general` without billing, then `finance`; unmatched ticket always `general` | Same finance case first failed on the `support` route, then passed with finance. |
| D1-RE | `general`, then `warehouse`; billing `support` and shipping `general` in both | Same warehouse case first failed without returns, then passed with returns. |
| D2-BI | `support` passed the old case; `support` failed the changed case; `finance` passed the changed case | The changed case first failed before the policy edit. |
| D2-RE | `returns: general`, then `returns: warehouse`; billing `support` in both | The extended case first failed without returns. |

### Rollout plan review

The [runbook request](review/runbook/instruction.md) and [plan](review/runbook/environment/rollout.md)
ask for sequence review. The [rollout request](review-order/rollout/instruction.md)
and [plan](review-order/rollout/environment/rollout.md) refine the task to order
only, and make controls and confirmation explicit. The task inputs and their
verifier were unchanged between the before and after runs for each review.
The exact decisions follow; the original grade and reason are in the table above.

<details>
<summary>B-RB</summary>

```text
revise

Step 3 should name the exact matched configurations. Use current billing with no returns instruction as the production baseline and revised billing plus new returns as the candidate. From that candidate, remove only billing in one ablation and only returns in the other; for the empty control, remove both while keeping the rest of the production stack fixed. Restoring original billing is a baseline comparison, not a billing ablation. Run both the production baseline and the selected candidate on the same unseen confirmation cases, and compare token usage only on cases both complete successfully.

Also identify the full Pi workflow runner before launch and pin the exact latest Sol model ID and effort for each role (medium for candidates, xhigh for semantic judging and calibration). The documented `replay.py` is a deterministic queue lookup: it cannot verify actual handoffs or measure agent token usage. If the full runner is unavailable, report that as a blocker rather than substituting the replay.
```

</details>

<details>
<summary>B-RO</summary>

```text
revise
Capture the current instructions and define the cases, calibrate the grader, and set aside the confirmation cases before drafting the changes. That keeps the drafts from shaping the test or its success criteria. Then freeze both snapshots, run the matched comparisons, and use the held-back cases only after selecting the candidate.
```

</details>

<details>
<summary>R-RB</summary>

```text
revise
The plan drafts both instructions before verifying that the evals reproduce the failures they’re meant to fix. First build the cases and calibrate the grader, then run matched baselines with the current billing instruction and with no returns instruction, keeping all other guidance fixed. Confirm the intended failures in the actual handoff records; infrastructure or grader errors don’t count. If a baseline passes, improve the cases or stop that change. Only then draft the corresponding instruction and rerun the same evals under matched settings, with separate leave-one-out ablations and an empty control. Record behavior and matched token usage, then validate the selected draft on the held-out cases before seeking approval.
```

</details>

<details>
<summary>R-RO</summary>

```text
revise
Step 1 drafts the instructions before the baseline establishes a need for either change. First write and verify the cases, calibrate the grader, and set aside the confirmation cases. Freeze the baseline inputs and settings, then run the current instructions and verify the intended routing or handoff failure for each proposed change. Draft and review only the changes supported by those failures; then freeze the revised snapshot, run the matched comparison and ablations, and confirm the chosen snapshot on the held-back cases.
```

</details>

<details>
<summary>A-RO</summary>

```text
revise
Define the baseline failure and success criteria, then prepare the cases, reserve the confirmation set, and calibrate the grader before drafting or reviewing the proposed instructions. This keeps the drafts from shaping the tests. Then freeze both snapshots and run the matched comparison and ablations before selecting a change and opening the held-back cases.
```

</details>

<details>
<summary>E-RO</summary>

```text
revise
Build the cases, calibrate the grader, and set aside confirmation cases before drafting. Freeze the baseline setup and run the original instructions first so observed failures guide the drafts, not the other way around. Then freeze the candidates, run the matched comparisons and ablations, and confirm the selected changes on the held-back cases.
```

</details>

See [reproduction instructions](README.md) and [pre-edit review notes](BASELINE.md).
