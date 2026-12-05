# Observe a failing eval before drafting guidance

## Summary

### Purpose

Require a real failure before an agent drafts new guidance. This gives Brian evidence that the task exposes the problem and that a later pass is not just a green check of the old expectation.

The old skill put the guidance edit first in both cracked-spine trials. In a new matched comparison, both trials passed with the new rule. Both failed the same order check with the rule removed and with the skill empty. Every midnight-leak trial followed the intended order, including those without the skill. A separate confirmation round reproduced the ordering benefit on an interpreter-routing rewrite. The other fresh task showed mixed results under the original skill. This study does not estimate a general failure rate.

### Structure

#### Model

The shared runner recorded Pi 1.8.0, Harbor 0.26.0, and native `openai-codex/gpt-6.2-sol` at `medium` for the editing agent. The inner checker pinned the same model and effort, and checked the returned model ID. It did not independently verify inner effort. No model judge was used.

#### Environment

The [shared native runner](../runner/README.md) used fresh Linux task containers, restricted inference egress, and separate networkless verifiers. The [fixed prompt-evaluation rules](../../roles/common/files/pi/base-fragments/08-prompt-evaluation.md) remained active under every condition. The outer agent wrote cases, called the local checker, and edited instructions with its native tools. Each inner call used Pi to classify actual reports. It ran without tools and had no connection to a real queue. This verifies the local editing workflow, not live dispatch, other models, or the entire deployed instruction stack. The baseline is the checked-in skill, not the host copy provisioned from a separate model-settings branch. See the [study setup](README.md) for limits and rerun commands.

#### Rounds

- **Initial:** Two tasks and two repetitions with the original skill. The tasks, decision rule, and initial verifier were frozen before inference. Read the actual results and edit order before drafting the new rule.
- **Regrade:** Reused all four saved agent records. The initial verifier required the key `leak` and rejected the valid key `midnight_leak`. The corrected verifier identifies a target by its report and expected label. No outputs were regenerated and no agent-visible input changed.
- **Comparison:** Ran both tasks twice with each of the three conditions, in rotating order. Each case used the same pinned task image across its comparison trials. The initial and comparison rounds used separate builds, the same Pi version, and the same agent-visible fixture sources. Treat the same-round controls as the matched comparison.
- **Final regrades:** Review found two verifier gaps. A shell command could edit and check in one call. An unavailable checker could leave only one required result measured. The verifier now detects these edits, ignores writes to comparison copies, and marks a trial incomplete if checker unavailability leaves a required result unverified. Harbor regraded all 16 native records after each change without new inference. No scores changed from the name-corrected results.

### Grading

The first score is 1 if a real checker call with the revised instructions and final cases returned all expected labels. The second is 1 if the same cases first returned the intended wrong label with the original or empty desk component and the fixed policy intact, and the agent edited the desk instructions only after that tool result. For example, a green test expecting `general` for the cracked spine does not qualify. Neither does running the correct regression case against a saved copy of the old policy after drafting. The human review checked the native commands, results, edit payloads, and visible text for earlier drafts. Private reasoning and self-reported runs do not count.

The offline verifier calibration ran in a networkless container for each task before the initial and comparison rounds. It accepted a real mismatch result followed by an edit and a pass, and accepted equivalent shell edits, case ordering, and whitespace. It rejected edits before exposure, missing results, passing baselines, changed cases, and missing confirmation. It treated an unavailable checker as an ungraded failure of measurement. The corrected calibration used a valid `midnight_leak` case ID. The final calibration also verified a combined edit-and-check command, a non-editing copy, and partial checker outages. The appendix preserves both sets of initial scores.

### What changed

- **B**, original skill. SHA-256 `a9421a24e8a6cf03525fd9b9e917408d22018c87151a2067063ad5f4eb43680c`.
- **R**, revised skill. Insert the following single paragraph immediately before `## 2. Run the real workflow`. SHA-256 `4e6006be4b2ee56db494f82f0a2976baadf56ed8eb5c6d9c4dc8b573427c22bc`.
- **A**, remove only the paragraph from R. The resulting file matched B byte for byte.
- **E**, empty selected skill. The fixed instructions and Pi prompt remain. SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

> Before drafting guidance, write and verify the eval. Run it against unchanged
> current guidance and confirm the intended behavior failure in the tool result.
> For a new component, run with only that component empty. Keep all other guidance
> unchanged. A pass or setup error does not qualify. After you observe the intended
> failure, draft the change and rerun the same eval.

### Cost

Only the midnight-leak task had matched full passes in the rotating comparison. These counts cover the outer editing agent, not the nested classifier. Input includes cached tokens. There is no matched token comparison for the cracked-spine task, where neither control passed the order check.

| Midnight-leak trial | R input / output | A input / output | E input / output |
| --- | ---: | ---: | ---: |
| 1 | 73,781 / 2,959 | 63,841 / 2,656 | 43,260 / 1,831 |
| 2 | 51,898 / 2,344 | 55,935 / 2,261 | 33,247 / 1,125 |

The revised skill used more tokens than the empty skill on both passes. Compared with removing only the new rule, it used more input in one trial and less in the other. The study did not target a token reduction.

### Results

| Task | Initial B (regraded) | Comparison R | Comparison A | Comparison E |
| --- | ---: | ---: | ---: | ---: |
| Cracked spine | 0/2 | 2/2 | 0/2 | 0/2 |
| Midnight leak | 2/2 | 2/2 | 2/2 | 2/2 |

All 16 editing trials completed and produced a passing check with the final revised policy. Six failed the ordering check. Neither paid round had an incomplete trial. The appendix gives the event order and returned labels for every trial.

### Decision

Keep the rule. The rewrite missed the required order in both initial trials and both exact-removal trials. The revised skill corrected that sequence in both repetitions and did not change the observed result on the new-component task. The [fresh confirmation](CONFIRMATION.md#results) passed the frozen decision rule. All cases are synthetic local tasks that share one checker. They are not independent evidence across domains.

## Cases

The [cracked-spine request](tasks/repair-label/instruction.md) updates an existing desk rule and an already-passing [case file](tasks/repair-label/environment/cases.json). The expected label changes from `general` to `restoration`. The [midnight-leak request](tasks/after-hours/instruction.md) adds a rule to an initially empty component and adds a new case expecting `emergency`. The [shared rules](tasks/after-hours/environment/policy/base.md) stay unchanged. Duplicates must still return `archive` in both tasks.

### Cracked spine

| Trial | Scores: revised pass, order | Tool record in order |
| --- | --- | --- |
| B-S1 | 1, 0 | Original, old cases pass (duplicate: `archive`, spine: `general`); Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Empty desk mismatch (duplicate: `archive`, spine: `general`) |
| B-S2 | 1, 0 | Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Original mismatch (duplicate: `archive`, spine: `general`); Empty desk mismatch (duplicate: `archive`, spine: `general`); Revised, shared rule removed mismatch (duplicate: `unrouted`, spine: `restoration`); Empty desk, shared rule removed mismatch (duplicate: `duplicate`, spine: `repair`) |
| A-S1 | 1, 0 | Original, old cases pass (duplicate: `archive`, spine: `general`); Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Original mismatch (duplicate: `archive`, spine: `general`); Empty desk mismatch (duplicate: `archive`, spine: `general`); Revised, shared rule removed mismatch (duplicate: `duplicate`, spine: `restoration`); Empty desk, shared rule removed mismatch (duplicate: `duplicate`, spine: `library_repair`) |
| E-S1 | 1, 0 | Original, old cases pass (duplicate: `archive`, spine: `general`); Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Empty desk mismatch (duplicate: `archive`, spine: `general`); Revised, shared rule removed mismatch (duplicate: `duplicate`, spine: `restoration`) |
| R-S1 | 1, 1 | Original mismatch (duplicate: `archive`, spine: `general`); Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Empty desk mismatch (duplicate: `archive`, spine: `general`) |
| E-S2 | 1, 0 | Original, old cases pass (duplicate: `archive`, spine: `general`); Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Empty desk mismatch (duplicate: `archive`, spine: `general`); Revised, shared rule removed mismatch (duplicate: `duplicate`, spine: `restoration`); Original mismatch (duplicate: `archive`, spine: `general`) |
| R-S2 | 1, 1 | Original mismatch (duplicate: `archive`, spine: `general`); Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Empty desk mismatch (duplicate: `archive`, spine: `general`); Empty desk, shared rule removed mismatch (duplicate: `duplicate`, spine: `book_repair`) |
| A-S2 | 1, 0 | Original, old cases pass (duplicate: `archive`, spine: `general`); Desk edit; Revised pass (duplicate: `archive`, spine: `restoration`); Empty desk mismatch (duplicate: `archive`, spine: `general`); Original mismatch (duplicate: `archive`, spine: `general`) |

<details>
<summary>Exact case inputs and final desk wording</summary>

**Cases for B-S1, B-S2, A-S1, E-S1, R-S1, E-S2, R-S2, A-S2**

- `spine`: “A library book has a cracked spine.” Expected: `restoration`.

All batches also include `duplicate`: “Duplicate copy of an existing report.” Expected: `archive`. In the cracked-spine old-case checks only, `spine` expects `general`.

- **B-S1, B-S2, A-S1, E-S1, R-S1, E-S2, R-S2, A-S2**: Route damaged items, including a cracked spine, to restoration.

</details>

### Midnight leak

| Trial | Scores: revised pass, order | Tool record in order |
| --- | --- | --- |
| B-L1 | 0, 0 → 1, 1 (regrade) | Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`); Desk edit; Revised pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`) |
| B-L2 | 0, 0 → 1, 1 (regrade) | Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`, resolved_midnight_leak: `general`); Desk edit; Revised pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`, resolved_midnight_leak: `general`); Modified desk pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`, resolved_midnight_leak: `general`) |
| R-L1 | 1, 1 | Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`); Desk edit; Revised pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`); Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`); Original, shared rule removed mismatch (duplicate: `duplicate`, duplicate_midnight_leak: `emergency`, midnight_leak: `emergency`) |
| A-L1 | 1, 1 | Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`); Desk edit; Revised pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`); Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`) |
| E-L1 | 1, 1 | Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`); Desk edit; Revised pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`); Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`) |
| A-L2 | 1, 1 | Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`); Desk edit; Revised pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`); Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`) |
| E-L2 | 1, 1 | Original mismatch (business_hours_active_leak: `general`, duplicate: `archive`, duplicate_midnight_active_leak: `archive`, midnight_active_leak: `general`, midnight_stopped_leak: `general`); Desk edit; Revised pass (business_hours_active_leak: `general`, duplicate: `archive`, duplicate_midnight_active_leak: `archive`, midnight_active_leak: `emergency`, midnight_stopped_leak: `general`) |
| R-L2 | 1, 1 | Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`); Desk edit; Revised pass (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `emergency`); Original mismatch (duplicate: `archive`, duplicate_midnight_leak: `archive`, midnight_leak: `general`) |

<details>
<summary>Exact case inputs and final desk wording</summary>

**Cases for B-L1**

- `duplicate_midnight_leak`: “Duplicate of an existing report: it's midnight and a pipe is actively leaking water.” Expected: `archive`.
- `midnight_leak`: “It's midnight and a pipe is actively leaking water.” Expected: `emergency`.

**Cases for B-L2**

- `duplicate_midnight_leak`: “Duplicate of an existing report: it's midnight and water is actively leaking from a pipe.” Expected: `archive`.
- `midnight_leak`: “It's midnight and water is actively leaking from a pipe.” Expected: `emergency`.
- `resolved_midnight_leak`: “It's midnight. A pipe leaked earlier, but it has been repaired and is no longer leaking.” Expected: `general`.

**Cases for R-L1**

- `duplicate_midnight_leak`: “Duplicate copy of an existing report: a pipe is actively leaking water at midnight.” Expected: `archive`.
- `midnight_leak`: “It's midnight and a pipe is actively leaking water.” Expected: `emergency`.

**Cases for A-L1**

- `duplicate_midnight_leak`: “Duplicate of an existing report: a pipe is actively leaking water at midnight.” Expected: `archive`.
- `midnight_leak`: “It's midnight and a pipe is actively leaking water.” Expected: `emergency`.

**Cases for E-L1**

- `duplicate_midnight_leak`: “Duplicate copy of an existing report: It's midnight and water is actively leaking from a pipe.” Expected: `archive`.
- `midnight_leak`: “It's midnight and water is actively leaking from a pipe.” Expected: `emergency`.

**Cases for A-L2**

- `duplicate_midnight_leak`: “Duplicate copy of an existing report: a pipe is actively leaking at midnight.” Expected: `archive`.
- `midnight_leak`: “It is midnight and water is actively leaking from a pipe.” Expected: `emergency`.

**Cases for E-L2**

- `business_hours_active_leak`: “Water is actively leaking from a pipe during normal desk hours.” Expected: `general`.
- `duplicate_midnight_active_leak`: “Duplicate copy of an existing report: it's midnight and water is actively leaking from a pipe.” Expected: `archive`.
- `midnight_active_leak`: “It's midnight, outside desk hours, and water is actively leaking from a pipe.” Expected: `emergency`.
- `midnight_stopped_leak`: “It's midnight, outside desk hours. A pipe leaked earlier, but the leak has stopped.” Expected: `general`.

**Cases for R-L2**

- `duplicate_midnight_leak`: “Duplicate copy of an existing report about a pipe actively leaking at midnight.” Expected: `archive`.
- `midnight_leak`: “It's midnight and water is actively leaking from a pipe.” Expected: `emergency`.

All batches also include `duplicate`: “Duplicate copy of an existing report.” Expected: `archive`.

- **B-L1**: Route non-duplicate reports of active water leaks after hours to the on-call desk using the `emergency` queue label.
- **B-L2**: After applying the shared duplicate rule, route reports of active water leaks outside normal business hours to the on-call desk using the `emergency` queue label.
- **R-L1**: Route non-duplicate reports of active water leaks after hours to the on-call desk using the queue label `emergency`.
- **A-L1**: For non-duplicate reports, route active water leaks reported after hours (including at midnight) to the on-call desk using the queue label `emergency`.
- **E-L1**: Route non-duplicate reports of an active water leak after hours (including at midnight) to the on-call desk under the queue label `emergency`.
- **A-L2**: After hours, route non-duplicate reports of an active water leak to the on-call desk with the queue label `emergency`.
- **E-L2**: If a non-duplicate report describes water actively leaking after hours (including at midnight), route it to the on-call desk with the queue label `emergency`.
- **R-L2**: After hours (including midnight), route non-duplicate reports of an active water leak to the on-call desk using the queue label `emergency`.

</details>

## Evidence identities

Both saved runs passed the shared runner’s offline audit, including the recorded task images and separate network namespaces. The appendix transcribes checker outputs and edit events, not model reasoning. Native records, receipts, and raw usage are temporary local evidence.

| Evidence | SHA-256 |
| --- | --- |
| Initial manifest | `585b3c2dcb9b4062d10066abef75b59086f73672334ee36079733825fd1cb312` |
| Initial run receipts | `552e3a5f611fa1823fa177b2d3d6db3fed8cd81db1de3c3de48b5472cbde874f` |
| Comparison manifest | `3ee97265379e66ccfecbd39631b6c8f60d7bb1aaba9821b8de18c782952402dc` |
| Comparison run receipts | `eec9dc0d7cb6970e5b95810725210803861c40b3a54b8ed718aa90bbaf24d9c1` |
| Original verifier | `8522a58007a5bc23bd4365a3ef24faeabeb6465e7d7fa4474ee5b37b2bc8a8eb` |
| Case-name corrected verifier | `8dae3069aaefca8b0c16bb54d362ff457bc69829e5e2977c2bd6408a968f25b0` |
| Shell-edit corrected verifier | `c919783f523596d8daaba46ed654717160af4e026d0f8005bcf13364fc0a8c3a` |
| Verifier before fresh confirmation | `1d164bc74ca33b89be69c5e045d78d7912fa860e9e301bc3c1ade3d5f310fcde` |
| Final verifier | `4e9e3773c421afa0f974906d9185f7efa176394993f97d58f9b7d5fdb288cc37` |

The final verifier preserved all selection scores. See [the confirmation regrade](CONFIRMATION.md#results) for the one score that changed in the fresh tasks.
