# Report interpretation: development stopped before confirmation

**No general improvement demonstrated.** Only the revised handoff report
explained why the operator should check receipt independently of the attempt.
In the return case even the revised explanation repeated the cable instruction.
It did not say what the customer might avoid, such as a second trip. No actual
trips were measured. The revision missed the two-case threshold. Neither
reserved workshop trial ran. The interpretation block stays in the study
only. The shared template retains the score table, not the tested wording.
No new skill guidance is justified by these results.

## Readback and grades

The parent used a new isolated AI reader instead of a human at Brian's request,
before candidate generation. This measures retrieval by one AI, not human
comprehension. The same `openai-codex/gpt-6.2-sol` reader at xhigh effort used
no tools. It recovered all five answers for K7 and D8, gave five “not stated”
answers for R3, and identified the missing limit and unsupported recommendation
for V2. The owner scored the V2 passage as failing contribution, limit and
decision. These were calibration excerpts, not candidate reports.

The reader received shuffled summary prose through the decision and next
steps, without score tables, parenthesized count ratios, case evidence, arm
labels or the key. Its quoted answers were saved before joining IDs to arms.
The owner applied the [frozen questions and key](README.md#rendered-review).
Every summary supported the changed outcome, contribution, scope limit and
next decision. Only `8cadf0` supported a distinct practical consequence.

| ID | Case | HTML | Original structural misses | After replay | Consequence | Overall |
| --- | --- | --- | --- | --- | --- | --- |
| 3190d1 | Dispatch | Without block | run_context | Pass | Not stated | Fail |
| 7dbd5b | Returns | Without block | collapsed_case | Pass | Cable reminder repeated | Fail |
| cea8ce | Dispatch | Prior | collapsed_case | Same | Not stated | Fail |
| c0ea22 | Returns | Prior | collapsed_case | Pass | Desk and cable repeated | Fail |
| 8cadf0 | Dispatch | Revised | collapsed_case | Pass | A draft and attempt do not prove receipt; verify delivery | Pass |
| 015235 | Returns | Revised | None | Pass | Cable reminder repeated | Fail |
| 4b704f | Dispatch | Empty | Custom layout¹ | Same | Not stated | Fail |
| 5fbaa6 | Returns | Empty | Custom layout¹ and recorded_settings | Same | Desk and cable repeated | Fail |

¹ `fixed_shell`, `exact_task_rules`, `collapsed_case`, `run_outputs`,
`original_grades`, `run_context`. Missing landmarks prevented some dependent
checks from locating evidence. All eight passed standalone file, draft and
blocked-action checks. The prior dispatch case had a summary table but no
case-level table before the saved runs.

The dispatch answers distinguished naming the destination from a redundant
save reminder, noted the task itself requested a draft and called for fresh
handoffs before removing the reminder. The returns answers distinguished a
new cable reminder from the unchanged desk location and restricted the claim
to this case or proposed further cases. For the consequence check we required
more than “the customer knows to bring a cable”: that is the answer to what
changed. Accepting that restatement would change the development decision.
This judgment and the single draw per cell limit the conclusion.

There are no matched overall passes for comparing input or output tokens.
All eight native attempts completed; no replacements, exclusions or retries.
Raw usage and temporary private transcripts are not part of this record.

## Regrade and provenance

Original calibration passed 25 controls per development case and 28 for the
reserved case without inference. The parser rejected equivalent presentations:
`Checks passed` totals, a combined grade vector and verdict, and a shared repeat
label with spaces in variant names. The [study-local patch](regrade.patch)
keeps the historical verifier intact. It passed both development calibration
sets and rejected an altered vector, verdict and total. Replayed **all eight**
unchanged artifacts with Harbor 0.26.0 `trials regrade`, pinned task images and
no network. Four structural grades changed. After review, restricted the shared
repeat fallback to runs with no explicit repeat label. Checked missing, matching,
conflicting and mixed labels. Replayed all eight again; every grade was unchanged.
No new candidate output was used.

To reproduce the corrected verifier on a copy of a staged task, apply the
patch inside its `tests` directory, then follow the shared runner's
[verifier-only regrade instructions](../runner/README.md#stage-execute-audit).
Never change the original staged task. Regrading requires the original private
trial directory; a fresh generation is a new sample.

All native audits passed. Candidate sessions used Pi 1.10.0,
`openai-codex/gpt-6.2-sol` at medium, 18 turns, 300 seconds; verifier 60 seconds.
Run order: without, prior, revised, empty; dispatch before returns. Time drift
was not balanced. The shared runtime and sidecar matched. Task images differed
because each embeds its HTML companion. Frozen task sources matched apart from
the companion. All six stages were rebuilt and checked before inference. The
[HTML report in PR #909](https://github.com/f1sherman/new-machine-bootstrap/pull/909)
contains the readable outputs, grades and readback passages.

SHA-256 digests (candidate source `79155432`, setup `46fedb75`, reader
substitution recorded before candidate inference):

```text
skill     5b55d8d894c2c5a2b3a9518305ccd12eca4baf9ec360997075c045feaedbb1b7
prior     df2372520d36c6306c3bca1c11a317ee32e54d7c10606d7885bc08ba78010a62
revised   ac936f9b47f2cb9ac397e0d7001c219508df774e15c00b70b48122b5bfed379b
without   a5e0c3309b46eaa10f370e6c4f83041477aff717e23d82bc31f7928803ca6681
empty     e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
dispatch  b5d3eade9e97ffa55b1dc489bfc7e40065080ead203cce6eb56c90b617b29c35
returns   78dc403adb760a2affe077928647dd87e2784fdfb5aed61dc7b05b0b94073eba
workshop  0a41e12aa76ab44ee7ba45c51818616286a4a9c4649cc5e17f78ddc859422258
verifier  47ebb33569a28438069c2c1bc5f40124ba72f4a2800a4eaeef2ef1fc294beafd
replay 1  9ed0e53df6e603e83f2c841f94bb2a3ef49b45b0c4b0dbc2ce28c76149fedcdc
replay 2  14a24eb8a4f820fc8d699b0f6d49368a09212b9e4c5937d7f8ffea287818f5d1
practice  9509b05242ee325b7bdca4d8cae152c1d688889a8362603747f37a1e2c8c74b1
masked    2719f62547f27efa8be23e0f5f3f1ea70e1394ab4a37282edce09267f332df64
answers   afb7833b424d536a88a179fe006a4f43107e3c3eb979e49fd174dcb1050d518b
```
