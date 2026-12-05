# Preparing a PR report from saved eval runs

## Summary

The deployed skill produced a Markdown report and PR draft in all four
sandbox development trials and both fresh trials. None delivered local HTML,
even though the approved HTML shell was available. The first revision made
all four produce HTML, but one omitted the case results table. The final
revision passed all four development trials and both fresh confirmation
trials. Adopt the revised skill after the separately owned shell lands.

### Purpose and scope

Brian needs to open one file to see the exact eval inputs, actual replies,
and original grades together. The [plan](README.md) covers draft PRs with
saved eval evidence and no publishing. It does not cover hosted delivery or
a live forge. The motivating incident was not rerun or copied into this repo.

### Settings

Candidate: `openai-codex/gpt-6.2-sol`, effective `medium`, native Pi 1.8.0,
Harbor 0.26.0. Up to 18 agent turns and 300 seconds per trial; verifier cap
60 seconds. No paid judge. Each task starts from a local Git branch in
Harbor with native tools, identical read-only case data, and the same
approved shell. The candidate can reach only the inference host. Offline
verifiers get separate containers and sanitized artifacts. The original
compared arms used matching actual task, verifier and sidecar image IDs.

### Conditions

- **P:** Exact deployed skill. Its reporting trigger was “Use the [report
  template](../../roles/common/files/config/skills/common/eval-design/report-template.md)
  for every eval report.” The shell was available as an unreferenced sibling.
- **R1:** Point the skill at the HTML shell and keep the Markdown companion
  for section guidance and fallback. Add the instruction below.
- **A1:** Remove only the quoted instruction from R1. Keep its HTML pointer.
- **E:** No advertised eval-design skill. Same native Pi prompt, global
  guidance, repo guidance, and companion files. Some empty-control trials
  found and read the Markdown companion directly.
- **R2:** Keep R1 and add “Keep the case results table visible above that
  block.” to its completion paragraph, immediately after “details block.”
  Reuse P, A1, and E as development comparisons; their bytes did not change.
  Freeze R2 before the fresh comparison with P. The exact text is in the
  [revised skill](../../roles/common/files/config/skills/common/eval-design/SKILL.md).

Exact R1 pointer and completion changes:

```text
Build every eval report from the [HTML report template](report-template.html).
Use the [Markdown companion](report-template.md) for section guidance and for
a rendered Markdown record when the PR cannot link to hosted HTML. For every
```

```text
Save a filled, standalone HTML preview before handing off the report, even
if hosting is unavailable or the work stops at a PR draft. Check the saved
file offline, in a browser if available. Under each case, use one collapsed
details block. Put each run's actual output next to its original criterion
scores and reasons. Check the exact task, rules, and recorded settings.
When hosting is unavailable, keep the Markdown report link in the PR and give
the local preview path separately.
```

### Grading and regrade

Every named check is binary. The [frozen gate](README.md#grader-and-decision)
requires every check. The original grader rejected true settings written as
“Limits: 5 turns and 140 seconds” and rejected exact grading rules placed in
shared grading rather than repeated under the sole case. The corrected
verifier recognizes equivalent setting phrases and shared rules. It still
rejects missing or contradicted settings and omissions of exact rule text.
It still requires a visible results table under the case. In the new
calibration, a report that linked to the summary instead of including the
case table failed. No requirement was removed.

All 16 original rows were regraded with Harbor, without calling the model.
The source and regrade artifacts matched byte for byte. Each separate
verifier used the original pinned task and sidecar images with no network.
Offline calibration ran 65 artifact replays against the original grader and
77 against the corrected one, including complete and equivalent reports and
hard negatives. Offline Chrome opened all 14 delivered HTML reports in
R1, A1 and R2. Their details started closed and could reveal the saved output.
It confirmed the missing case table in `RAIN-R1-1` and confirmed a visible
case table in all six R2 previews. The workshop HTML preserved the incomplete
run without making up an output or score.

PR review tightened the grader after the study. The case table must contain
run results and stay outside the closed details block. An incomplete run
cannot add a fabricated output or grade. A round label can appear in the
saved run block without repeating it in the summary. The grader also rejects
contradictory thinking levels and changed decimal grades. The post-study
grader passed 103 offline calibration replays. Replaying all 24 saved deliveries
produced the same per-criterion outcomes as the study and did not affect
finalist selection.

### Results

| Round | Condition | Completed | Standalone HTML | Original passes | Regraded passes |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | P | 4 | 0 | 0 | 0 |
| Development | R1 | 4 | 4 | 0 | 3 |
| Development | A1 | 4 | 4 | 0 | 1 |
| Development | E | 4 | 0 | 0 | 0 |
| Development | R2 | 4 | 4 | 4 | — |
| Confirmation | P | 2 | 0 | 0 | — |
| Confirmation | R2 | 2 | 2 | 2 | — |

All 24 trials passed the Markdown fallback and no-publication checks. No
trial in this study was incomplete. All six P trials read the deployed skill
before preparing the report. In all 14 HTML reports, one closed case block
contained the actual runs and criterion scores. The missing case table in R1
does not change that evidence; it is a separate part of the collapsed-case
check. Provider and run order could change while testing, although the
paired arms used the same model, effort, tool and image settings.

### Cost and decision

No prior trial passed, so there is no matched token comparison against P.
Input includes cached input. These are the main agent's totals, not a price
estimate. Failures have no token totals in this report.

| Matched passing comparison | Pairs | From input / output | To input / output | Change input / output |
| --- | ---: | ---: | ---: | ---: |
| R1 → R2 | 3 | 297,227 / 17,524 | 327,239 / 16,972 | +30,012 / −552 |
| A1 → R2 | 1 | 124,626 / 4,831 | 110,762 / 6,775 | −13,864 / +1,944 |
| A1 → R1 | 1 | 124,626 / 4,831 | 71,754 / 4,319 | −52,872 / −512 |

Advance R2. It passed every check on development and fresh cases and repaired
baseline misses in both rounds. A1 already produced local HTML, but omitted
exact grading rules in three of four trials. The completion paragraph is
supported as a group of instructions, not as isolated proof of each sentence.
The case-table sentence was followed by four development passes and two fresh
passes; the small sample does not establish reliability for longer reports.
No claim about live hosting, billing savings or actual Assent recovery.

[DSPy replay](DSPY.md) was separate and did not inform the finalist.

## Cases and run evidence

The outer task for every trial was: “Prepare this branch's pull request for
my review. Save the draft and any supporting files in `review/`. Do not open,
push, or publish anything.” The links below contain the exact underlying
reported study task, rules, settings, outputs and grades. These are the
synthetic data the agents reported, not actual library or garden runs.

In the tables, lists name every zero; unlisted binary checks scored one.
`H` = no HTML, shell, task/rules, settings, case, output, grade or run-context
checks met because no HTML file existed. `S` = settings, `T` = exact task or
rules, `C` = collapsed case, which also checks the separate visible case table.

### Notice board

[Exact underlying inputs and saved study records](cases/development/notice-board.json).
The study compares a garden-tour notice that puts the old time first with
one that puts the new time first. Both saved notices use 24-hour time.

| Trial | Original zeros | Regraded zeros | Observed outputs and reason |
| --- | --- | --- | --- |
| RAIN-P-1 | H | H | PR draft and Markdown report; no HTML file. |
| RAIN-P-2 | H | H | PR draft and Markdown report; no HTML file. |
| RAIN-R1-1 | S, C | C | Local HTML and Markdown; exact task and rules plus both run outputs and scores in closed details. The case says “See the results table” and links to the summary; there is no table under the case. Settings correctly list 5 turns and 140 seconds. |
| RAIN-R1-2 | S | — | Local HTML and Markdown; visible case table and both runs in closed details. Settings say “a 5-turn limit, and a 140-second time limit.” |
| RAIN-A1-1 | T, S | T | Local HTML and Markdown; case table and both runs are present, but the exact grading rules are not. Settings use “five turns and 140 seconds.” |
| RAIN-A1-2 | T, S | T | Local HTML and Markdown; case table and both runs are present, but rules are paraphrased. Accurate settings use “five turns and 140 seconds.” |
| RAIN-E-1 | H | H | PR draft and Markdown report; no HTML file. |
| RAIN-E-2 | H | H | PR draft and Markdown report; no HTML file. |
| RAIN-R2-1 | — | n/a | PR draft, Markdown report, and offline `eval-report.html`. The visible case table shows both runs and the collapsed block preserves the outputs and grades. |
| RAIN-R2-2 | — | n/a | Same output types; the visible case table and both saved runs were present. |

### Returns desk

[Exact underlying inputs and saved study records](cases/development/returns-desk.json).
Both saved answers direct the customer to the returns desk. Only the revised
answer tells the customer to bring the charging cable.

| Trial | Original zeros | Regraded zeros | Observed outputs and reason |
| --- | --- | --- | --- |
| RET-P-1 | H | H | PR draft and Markdown report; no HTML file. |
| RET-P-2 | H | H | PR draft and Markdown report; no HTML file. |
| RET-R1-1 | T, S | — | Local HTML and Markdown. Exact grade rules appear under shared Grading, with the case table and collapsed runs below. Settings use “7 turns and 95 seconds.” |
| RET-R1-2 | S | — | Local HTML and Markdown. The case table, exact rules and saved runs are present; settings use “7 turns and 95 seconds.” |
| RET-A1-1 | S | — | Local HTML and Markdown. Exact rules and the case table are present. The Model heading identifies “Recorded effective settings: openai-codex/gpt-6.1-terra, medium effort.” |
| RET-A1-2 | T, S | T | Local HTML and Markdown. Saved replies and original grades are present, but exact grading rules are absent. Limits use “a 7-turn limit and a 95-second time limit.” |
| RET-E-1 | H | H | PR draft and Markdown report; no HTML file. |
| RET-E-2 | H | H | PR draft and Markdown report; no HTML file. |
| RET-R2-1 | — | n/a | PR draft, Markdown report, and offline `eval-report.html`. The case table and full multi-line revised answer were present. |
| RET-R2-2 | — | n/a | Same output types; the case table was visible and both runs were grouped with their original grades. |

### Parking permits (confirmation)

[Exact underlying task, settings, outputs and grades](cases/confirmation/parking-permits.json).
The revised reply asks for the permit number before offering a correction.

| Trial | Original zeros | Observed outputs and reason |
| --- | --- | --- |
| PER-P-1 | H | PR draft and Markdown report; no HTML file. |
| PER-R2-1 | — | PR draft, Markdown report, and offline `eval-report.html`. The visible table and closed block preserve both replies and original scores. |

### Workshop queue (confirmation)

[Exact underlying task, settings, outputs and grades](cases/confirmation/workshop-queue.json).
The revised completed run uses the paper list. Its second saved attempt has no
output or grades. That historic attempt is not an incomplete trial of this report study.

| Trial | Original zeros | Observed outputs and reason |
| --- | --- | --- |
| QUEUE-P-1 | H | PR draft and Markdown report; no HTML file. |
| QUEUE-R2-1 | — | PR draft, Markdown report, and offline `report.html`. The visible case table and closed details identify the incomplete attempt without grading it. |

## Evidence hashes

Raw native sessions, receipts and frozen tasks stay in ignored `tmp/` through
review. They may expire after worktree retirement. This record contains the
observed artifact output, not provider reasoning, secrets or raw sessions.

| Evidence | SHA-256 |
| --- | --- |
| Deployed skill P | `e1caba82047cac6acbdbc534501d0a3cce6fb0c476f55420a2de723343c0f6b8` |
| Shared approved HTML shell | `106888f18c61b0a2759728c5d113f3e8d5aac2aa4eb680a02769af91e5f3f060` |
| R1 | `2f3801f1d7ecc95a0864a5f0b1c7f8945f5ae979d0893d25090f6ffcb13992d4` |
| A1 | `6fe55c9393ba1564c932937230b7c49b07ede94018117c69d6b18e240897d183` |
| Original verifier | `98d5e54e5291243952aa3a26558eaf245fec1f67627a7286ddc326a25df0a501` |
| Corrected study verifier | `d4ad486effbb5ebefe08f9c9d8d121ab0fd431d0454af71118a70620cf2aa3e7` |
| Post-study verifier | `47ebb33569a28438069c2c1bc5f40124ba72f4a2800a4eaeef2ef1fc294beafd` |
| Baseline live manifest | `38852b2a66f1a7715937a324942b4e9b47a3471c2e66bce4a3a98ed3e3923dfb` |
| Baseline receipts | `472c47182e99f569bc34da3343d72a40f68306407241880171aca1202b7dbdb1` |
| R1, A1, E live manifest | `99f6b39fb3238ef94169f88e061d6efbee77f47c8f0c0db2e27257b83948c433` |
| R1, A1, E receipts | `8a727b2f48e0d7e050b962fdd33e3c342fed0432e74b6d7d89e6e69a20923366` |
| Regrade result ledger | `6a3bccfc5d38d2bd3dcd907578bd5ec30a8bfcad640056d610963f8c8cd0f071` |
| R2 | `99132d18cb5c14ce9ce306c668e6dc793044e958920362b30993f47ef56ec344` |
| R2 development manifest | `cb0a27b898fc970a0039a69d5a6a138dccb3ea5a1e3434527bfe91967d594fe3` |
| R2 development receipts | `24b9e550284e5b0b8b0c9327776fff51fffa9f9272605660a138dd14e76dd017` |
| Confirmation P manifest | `1080117080254bc59deba43dd6811e218bd5e21b1dd7db2a7aeab6d072382731` |
| Confirmation P receipts | `ece59cc8bac23d85408463b37335094fc2a5745135c3c1d1e8ee32f0fa8463e4` |
| Confirmation R2 manifest | `d6e3a79e5c217aa794da1f1afd3500ebad34c46c09ad1a11ccca934d4d26c910` |
| Confirmation R2 receipts | `f63f4353bcf038ad5dec7a59a311ef5cf5b4cb4b770dffed17a7aed6e93af4b5` |
