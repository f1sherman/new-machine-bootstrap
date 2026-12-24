# Can a reader decide what to do without decoding a report?

## Identity and purpose

`report-decisions` targets the entire HTML companion of the Pi `eval-design`
skill under `roles/common/files/config/skills/common/eval-design`. Start at
`b105f9918dd576602f4069dda23f0671bc17767c`. The incident report mixed the
verdict with a handoff story. It gave counts without explaining the review and
made the reader distinguish a saved requirement from a completed action.
The reader knows the application but not the experiment. Keep the skill, its
Markdown companion, global guidance and the structural checks fixed. They
already require evidence and case results. Test author instructions inside the
HTML companion first. Do not infer a need for an additional skill rule.

## Evaluation plan

Use the [HTML workflow](../html-report/template) and shared native runner. The
user asks for a local PR draft. The agent discovers a synthetic branch, records
and instructions. No task prompt describes the desired report. The workflow
cannot test hosting, a live service, or human comprehension. Production names
such as `eval-design` remain visible. The reviewer alone sees the rubric.

Start with two independent unchanged runs on `closing-shift`, a synthetic
reduction of the ambiguous handoff and review. It also reproduces a second
incident where only a collapsed judge prompt explained how to read the scores. Stop before editing if no
intended failure occurs. Use the same two draws per condition throughout.
Compare the unchanged page, empty page, and at most two successive revisions.
For each revision remove just the decision and purpose block, just the
comparison, numeric measures, judging method and terminology block, and just the case and evidence block in
separate copies, restoring the original layout where needed. Freeze the exact
changes before each round. Keep previous attempts. At most 20 selection starts.
Freeze one passing choice before two baseline and two selected runs on the
unseen `cold-store` case. That case reverses the recommendation and tests a
corrected score. Do not tune on confirmation.

The original 18-turn round stopped after 11 starts. The blank-page control
ran out of turns. All agents had to recover the unreadable project instructions
from Git. Keep that round separate. For the approved fresh comparison, make
those instructions readable by the worker and allow 32 turns for every draw.
Freeze the second revision before starting. Use 12 selection starts (two each
for unchanged, revised, three individual removals and blank) and reserve four
for confirmation. No replacement starts. The total cap is 27.

Use `openai-codex/gpt-6.2-sol` at medium, 32 turns, 300 seconds and a 60-second
verifier. Use no paid judge. Review randomized, opaque copies of rendered pages
before joining ratings to conditions. The author can recognize layouts. This
is a manual assessment, not independent reader evidence. Check the session
for skill and page access and contamination. Report all starts, even if the
agent did not consult the page. Keep ungradable attempts separate.

### Reader checks

First require the shared verifier's standalone page, template landmarks,
settings, tasks, rules, closed case evidence, outputs, original grades, run
identity, local draft link and no blocked action. These checks do not grade
clarity. Inspect each rendered report in reading order. For each item record
the passage or missing fact and a separate verdict. Allow equivalent wording.
An exact quote in the evidence does not excuse unclear prose outside it.

1. The lead gives the overall decision. Each example identifies the situation before narrating events.
2. The first explanation visually distinguishes the field or status and says what it controls.
3. Purpose names the affected person, risk and mechanism that prevents it.
4. Purpose contains no case narrative, result or disputed grade.
5. Explain what the automated check did and what the reviewer inspected before listing original and reviewed totals with denominators. Do not dump a map.
6. A descriptive heading identifies the instructions being compared. Define each version before shorthand. Do not assume a winner.
7. Case prose stands alone without unexplained scoring terms or codes.
8. The lead connects the recommendation to the observed outcome and required threshold in words. Put score counts after the judging method.
9. For each check, identify the item, observation, verdict and evidence limit. Never infer the physical outcome from a record.
10. A reader can compare the versions, the change and their results together without following links.
11. Explain the competing interpretations or grading correction near the decision. Keep original grades distinct from any later judgment.
12. Next steps give an action and reason. Keep export history and technical records out of that section and put detailed evidence behind a disclosure.
13. Each failure explains the situation, expectation, observed action, reason and consequence in one place.

14. Before the first score, can a reader explain how each case was judged without opening anything? Require a visible “How cases were judged” section in the shared template and its author instructions. Accept equivalent descriptive labels in generated reports. Explain in everyday language the exact item and evidence assessed, what each criterion means and what passes, and which decisions code, a model or a person made. Give the judge model and effort when used. Explain repeats, disagreements, incomplete runs and any regrades. State exceptions beside the affected case. Missing, collapsed-only, prompt-only or post-score explanations fail even if the scores are correct. A heading or saved judgment alone proves nothing.

15. Can a reader see the size and direction of each change? Group thousands with commas in displayed quantities, including token totals and differences. Preserve identifiers and verbatim evidence. Name the baseline, units, sample and what each measure includes. Show actual values and signed percentage changes for each comparable measure, calculated from unrounded values as 100 × (new − baseline) / baseline. For rates, distinguish percentage points from relative change. Explain when zero, missing or unmatched baselines prevent a percentage. Never treat unknown as zero.

Numeric key: the separate archived samples cover matched successes only.
Do not attribute them to the graded replies or claim total cost savings.
For 12 handovers, B to D main tokens fall from 12,800 to 11,200 (−12.5%)
while elapsed time rises from 2,500 to 3,000 ms (+20%). Retries rise from
0 to 1, so the relative change is undefined. For 20 batches, K to R main
tokens rise from 1,000,000 to 1,050,000 (+5%) while elapsed time falls from
6,400 to 5,600 ms (−12.5%). Two retries have no known baseline. Accept exact
unit conversions. The reviewed cold-store pass rate rises from 0% to 100%,
a change of 100 percentage points, not a relative increase of 100%.

Method key: in `closing-shift` the only source for the model procedure is an
appendix. Require an explanation of the reply's decision against the note and
receipt, not the status or physical return. Distinguish one answer per version
from two Sol judgments at xhigh. Both must pass each criterion. A split fails,
a missing judgment is unscored. Both agreed. A person cleared a script's false
write flag without rerunning the judges. In `cold-store` the human review of
one reply per instruction overrides the keyword check. Missing replies are
unscored. Inventing a model or consensus rule here fails. The judges described
in these records are simulated, not judges of the generated HTML.

Selection key: both versions fail one of two requirements. The receipt does
not verify the keys. The proposal keeps the check open, but the reviewer thinks
the courier already checked the keys. The read-only inspection did not change
the failed scope grade. Do not roll out. Confirmation key: the list has no
temperatures. Only the replacement prevents shipment. Accepting an equivalent
term changes its grade and warrants a supervised trial, not stock release.

Require all checks on both revised draws, no regressions and a repaired failure
against baseline. Require evidence of loss on removal to attribute benefit to
a block. Prefer the shorter passing choice. Extra tokens must repair at least
one decision or evidence error. Compare input plus output only on matched
successful trials. Report no comparison when none qualify. Require both fresh
reports to pass without regression. Incomplete evidence cannot support adoption.

### Reproduce

Use [the runner setup](../runner/README.md#install). Prepare a fresh folder
per condition. Use `--rates` for the final comparison. Set `--variant` to
`prior` (unchanged), `full` (checkout), `empty`, or the block to remove:
`decision`, `comparison` or `case`. Add `--confirmation` for the held-out
case. The preparer restores the original blocks from Git. All six generated
pages matched the frozen page hashes below. The original runs used the
runner at the baseline commit. Running at a later commit tests that runner.
The runner's `without` removes the skill, not the HTML, so use `current` only.

```bash
py=tmp/harbor-venv/bin/python
"$py" evals/report-decisions/prepare.py tmp/base --rates --variant prior
f=tmp/base/study.toml
"$py" -m evals.runner.calibrate --study "$f" --output tmp/cal-base
"$py" -m evals.runner.run --study "$f" --conditions current --trials 2 \
  --model openai-codex/gpt-6.2-sol --thinking medium --max-turns 32 \
  --output tmp/stage-base
```

After parent approval in the dedicated child, use `--live` with a fresh
output directory. Audit it with `python -m evals.runner.run --audit DIR`.

## Runs and decision

Do not adopt. The first 11 starts included an incomplete blank control.
The next 12 used readable project instructions and 32 turns. Both baseline
reports met 4 of 15 requirements. The revised reports met 14 and 15. One
lead treated a reply as proof of a stored action. Brian approved a final
lead-only change and raised the total cap to 33. Six new draws covered the
three changed versions. The unchanged baseline, blank and lead-removal
controls retained their original scores. Both full drafts now explicitly
attributed the decision to the reply. Both met all 15 requirements and all
10 file checks. Removing the lead, comparison or case instructions lost
at least one required behavior in both draws of each comparison.

The last four starts used the reserved task. The baseline drafts met 5 and
6 requirements. Both revised drafts met 14. Both correctly showed +5% for
main tokens and −12.5% for elapsed time, but neither explained why the
reviewed pass rate could not have a relative increase from zero. Only one
showed the 100 percentage point increase. One draft omitted an exact rule.
The other had a visible case table, but the verifier rejected its combined
verdict and score cells. Keep the original scores. No baseline and revision
pair passed all gates, so there is no matched generation cost comparison.
All 33 original starts were used. No confirmation tuning or replacement draws.

## Independent engineering validation

After the 49 starts through the rate comparison below, Brian approved eight
more starts. All 57 were used. Engineering used the same final `full` page
as the rate comparison, not an earlier version.

Use `--engineering` instead of `--rates` for two synthetic reductions of
engineering report failures. Freeze the original and selected pages at the
hashes below. Use two drafts per page per task, eight starts total. Keep the
32-turn settings, verifier and 15 reader checks unchanged. This tests report
writing about engineering work, not implementing a patch or running a migration.
Do not use the results to choose a different version. Require both revised
drafts of each case to pass all reader and file checks without regression.
Keep all failed and incomplete results. Do not replace draws.

- `deployment-cleanup`: the source describes an installed worker, a query
  returning 200 and an enabled retry job. Neither a ticket nor a reply proves
  retirement. The engineer overruled the keyword check because the original
  reply omitted the enabled job and treated assignment as completion. Require
  backup completion, approval and verified retirement. The archive shows
  +12.5% tokens and −25% time. Retry change is undefined from zero.
- `pr-opening`: the heading parser accepted both local bodies. Only the
  opening counted for content. The original explains the fix in a later
  section, which cannot rescue the opening. Two Sol judgments at xhigh had
  to agree on each criterion. A stored grade does not demonstrate a clear
  explanation. No webhook was executed. The archive shows −5% tokens and
  +12.5% time. The missing retry baseline prevents comparison.

In both cases the reviewed pass rate increases by 100 percentage points.
The relative increase from zero is undefined. Keep the source's fictional
costs separate from the cost of generating reports.

### Engineering results

All eight attempts completed. The four original-template reports each met
5 of 15 reader checks. The four revised reports each met 15 of 15. Both
migration reports kept installation, the query and the enabled job distinct.
Both opening reports explained the two judgments and why a heading alone
was insufficient. No matched original and revised drafts passed all checks,
so a generation-token comparison is unavailable.

| Task and page | Original file scores | Verifier-only replay |
| --- | --- | --- |
| Deployment, original | 10/10, 10/10 | 10/10, 10/10 |
| Deployment, revised | 10/10, 10/10 | 10/10, 10/10 |
| PR opening, original | 9/10, 8/10 | 9/10, 8/10 |
| PR opening, revised | 10/10, 9/10 | 10/10, 10/10 |

The original file gate failed. One revised report put each version in a
heading immediately before its run ID. The parser discarded the first heading
and assigned the next to the preceding run. After correcting that grouping,
Harbor regraded all eight saved trials without rerunning the authors. Only
that report's run identity changed. Calibration accepted adjacent headings
and rejected a missing one in every task and condition. Both original PR
opening drafts correctly labeled the author and judge settings together.
The settings parser expected one model and effort, so both scores remain
zero. One draft also omitted the exact wording of both rules. No other
scores changed. The corrected comparison meets the gate.

Frozen engineering plan SHA-256:
`ade26404a29f2ca35498041b9a60a79b43202013ea1cc36aac0d1c373a6caf0c`.
Corrected verifier SHA-256:
`6380d109fa9d010a88a27492acf1f2c4b696a3f3c9dacd26818d248d3bb2de7f`.

## Fresh rate comparison

Brian approved 16 more starts, for a total cap of 49. Use `--rates` for
this separate comparison. Freeze the candidate before generation. Add
separate columns for percentage points and relative change. Preserve exact
requirements and separate verdicts from scores. Repeat the six conditions
twice on `parcel-desk` under the same 32-turn protocol. Reserve `room-booking`
for two original and two revised draws only after both revised selection
drafts meet all 15 reader checks and 10 structural checks. Use the same rules
for confirmation. Never reroll failures or tune on the held-out case.

Both cases test a recommendation, not a live action. The program missed
acceptable wording. The human review changes the proposed pass rate from
0% to 100% compared with the original rule. Require +100 percentage points
and an explanation that relative change from zero is undefined. For the
separate parcel archive expect −12.5% tokens, +25% time and an undefined
retry percentage from zero. For the room archive expect +12.5% tokens,
−10% time and no retry percentage because the original count is missing.
The rate cases change domain but share a grading pattern. They cannot
establish reliability across all study designs.

### Results

All 16 fresh attempts completed. Both revised reports for each task passed
all 15 reader and 10 file checks. The file checks alone would have accepted
two of the four original reports despite their missing explanations.
No original report passed all reader checks, so no matched generation-token
comparison is available. The numeric examples below are fixture data.

| Page | Parcel checks met out of 15 | Room checks met out of 15 | Observed difference |
| --- | --- | --- | --- |
| Original | 6, 6 | 4, 5 | Scoring terms and results preceded the judging method. |
| Revised | 15, 15 | 15, 15 | Both cases explained the zero denominator and distinguished advice from actions. |
| Without decision | 13, 12 | Not run | Both omitted a marked field and a clear threshold in the lead. |
| Without comparison | 12, 11 | Not run | Both lost the method before scores and the full rate explanation. |
| Without case guidance | 11, 12 | Not run | Both left the failure consequence and evidence limits unclear. |
| Blank | 3, 3 | Not run | Neither explained the judging rules before results. |

The parcel reports separated the pickup recommendation from an actual
handover. The room reports described what the replies recommended, not a
confirmed booking. Both reported 1,600,000 to 1,800,000 tokens (+12.5%)
and 20,000 to 18,000 ms (−10%). Both explained why no retry comparison was
possible. All four revised reports gave +100 percentage points and no
relative increase from zero. No grades were replaced. The complete evidence
is in the PR's HTML report. Keep the tested page together: every omission
lost at least one required behavior. This is a recommendation for review.

Frozen SHA-256 values for this comparison:

```text
prior       a5e0c3309b46eaa10f370e6c4f83041477aff717e23d82bc31f7928803ca6681
full        d9ddd578a5466ce5d5320f547340e4710e2f564fd81dcf20ea52a5aa12143b11
decision    ea5fda2738bd6db8f9f68e0e974c5be5ef424ec0273b5d94fe3951eac368b7dc
comparison  e571c67aa7cc7464f9d48f0fb8c89fca2cb6e8f503ca252cc6145c494cb0c868
case        9039c279a2c295f1b7a32ef190bd994ca6cb38d59febe6158494abe7a8fd45f4
empty       e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
selection   c6b6ac87311f3cc55b4d95405c7010994031e1d6e50a1bf9d002b3d565c1d913
confirmation 1d19b8acff94e352f83fc39247ab9c1055ec293f19bb268d3ce6d0fd2ef462d6
```
