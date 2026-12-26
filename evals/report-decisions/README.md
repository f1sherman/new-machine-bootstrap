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

For a separate 32-turn comparison, make project instructions readable by the
worker and allow the same turn limit for every draw.
Freeze the second revision before starting. Use 12 selection starts (two each
for unchanged, revised, three individual removals and blank) and reserve four
for confirmation. No replacement starts.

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
case. The preparer restores the original blocks from Git. Running at a later
commit tests that revision of the runner.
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

## Independent engineering validation

Use `--engineering` instead of `--rates` for two synthetic reductions of
engineering report failures. Freeze the original and selected pages before generation. Use two drafts per page per task, eight starts total. Keep the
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

## Fresh rate comparison

Use `--rates` for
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
