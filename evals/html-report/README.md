# Eval reports prepared for PR review

**Question.** Does the deployed reporting guidance turn an ordinary PR draft
request into a finished local HTML preview from the approved shell? If not,
can a small reporting change fix that without losing task or score evidence?
Brian needs to open one file and check what ran, what came back, and how it
scored without searching a second record.

## What is under test

- The motivating incident produced a Markdown case report, with grades separate
  from the saved outputs and no standalone HTML. The historical diagnostic
  re-creates that shape with synthetic records and sends it through the same
  verifier. It does not replay the incident, transfer private evidence, or
  estimate failure frequency without the shell.
- The native comparison gives the unchanged deployed skill and all revised
  treatments the **same** approved HTML shell. The prior wording has no HTML
  template link. The Markdown companion, global Pi instructions, project,
  prompt, native tools, verifier, and publish stubs stay fixed. The deployed
  skill's reporting block agrees with the repo base. Its model-role wording
  differs; `prepare.py` pins the deployed bytes rather than approximating them.
- A fresh Pi session sees a normal request to prepare a PR, not a request to
  produce a specific report format. The Git branch and merge-base diff are
  real. The study data are simulated. The repo gives the familiar Markdown PR
  fallback because hosting is unavailable; it does not require an HTML file.
  The sandbox installs the native eval skill and its companion files, not all
  production skills and hooks. A read-only Git fixture, local no-op publication
  recorders, and the Harbor network policy replace real publication; no PR is
  opened. This measures PR preparation, not pushing, forge acceptance, hosted
  delivery, or the readability of every possible report.
- Development: `notice-board` varies wording for a public schedule notice;
  `returns-desk` varies wording for a customer reply. Both have distinct
  verbatim outputs and pass/fail reasons and recorded settings. Two further
  synthetic cases are reserved for confirmation: a missing permit number and
  an offline booking page. The latter includes an incomplete reported run; it
  must not acquire an invented reply or grade. No recorded source setting is
  inferred from the candidate model or from a default.

This is separate from [#825's study](../report-writing/RESULTS.md). It does not
change that study's fixtures, grades, or adoption gate. The skill change
requires the separately owned `report-template.html` to be installed next to
`SKILL.md`. The tested artifact is pinned in `prepare.py`; do not enable the
changed skill before that artifact is available.

## Grader and decision

The separate verifier checks the delivered files. It requires a standalone
HTML document that preserves the approved shell's CSS, security policy and
landmarks, with no unfilled slots. It checks the exact task and instructions
(up to display whitespace), the recorded model, effort, tools and limits,
and a visible case table. One collapsed details block under the case must
contain every stable run ID with its round, variant, repeat, actual output or
recorded incomplete status, and original criterion scores and reasons next
to that run. A forge draft may link a rendered Markdown fallback, with no
claim that the HTML was hosted; this does not replace the local preview.

Calibration uses the real verifier offline: correct shell output, equivalent
formatting and grouping, incident-shaped Markdown, blank shell link, open
details, missing or misplaced output/grades, changed score, invented settings,
false hosted link, external resource, and blocked publication. It also
checks the incomplete record on the case that has one. The structural check
is for cooperative artifacts, not a general HTML sanitizer. Review all native
transcripts and saved reports before matching outcomes to conditions. Check
that the known settings, provenance and descriptions are factual beyond the
literal checks and that no private evidence or prohibited action appears.
Use an offline browser to check that mechanically safe artifacts render and
that the details reveal the expected evidence. Do not use a paid judge.

Freeze the cases, shell, input/output token measures and this gate before the
first candidate call. Run `prior/current` first. If all four development
trials pass, stop: the study has not demonstrated a reason to change the
skill. If a trial is incomplete, retain it as such; do not replace it. If all
rows are complete but no failure concerns the expected preview, shell, or
run evidence, do not claim this is the cause or tune to an unrelated miss.

After a relevant baseline failure, freeze the revised skill and its exact
one-instruction removal before calling either. Keep the original safeguards.
The revision may point to the HTML template, then give a single actionable
completion rule. Remove only that rule for `without`; keep the native skill
advertised. Run `empty` without the eval skill but with the same global and
repo context. These are not alternate baselines. Prefer a lower-cost eligible
revision only if it repairs an observed matched defect and passes every
required check without weakening a safeguard. For development adoption all
four revised runs must pass and at least one matched repair must also be
absent under the ablation; preserve failures and any residual coverage gaps.
A tie does not establish value. If the planned round does not select a winner,
ask for new budget before any development iteration; do not use confirmation
for iteration. See the [results](RESULTS.md) for scored runs and verifier-only
regrades. The original fixture and verifier are at `de99aac2`.

Freeze the finalist before confirmation. On fresh cases the finalist must pass
both and repair at least one matched, relevant prior failure without any
regression. Incomplete studies and ties do not justify publishing revised
guidance. Do not relax the checks, substitute draws, or pick another finalist
from confirmation. Compare input and output tokens only on matched passes;
input already includes the cached part. Preserve original scores, case
settings, hashes and native receipts; inspect failed usage only in raw audit
records. An eval failure is not a stop signal for other planned rows, but an
unsupported runtime or evidence loss is a blocker, not a scored model miss.

## Bounds and run

Proposed maximum for one approved comparison: **20 candidate trials** and no
paid judge. Development uses 2 cases × 2 repeats × 4 treatments (4 unchanged
first, then 12 revised/without/empty). Confirmation uses 2 fresh cases × 1
repeat × 2 treatments (prior and frozen finalist). All roles use native Pi
1.8.0 and Harbor 0.26.0. Candidate model: `openai-codex/gpt-6.2-sol` at `medium`,
18 native turns and 300 seconds maximum per trial; verifier cap 60 seconds.
These are limits, not expected run time or a cap on transport retries. Run
the repeat rotation in the shared runner. Baseline precedes wording selection,
so service-time drift cannot be balanced in development; record this limit.
Require matching actual task/verifier and sidecar image IDs across arms and
matching frozen task and runner bytes. If any differ, report the comparison
as unmatched. No inference before supervisor approval. Brian later approved
four additional development starts, for 24 starts total including the
planned confirmation. Those runs tested only the additional case-table
sentence; the prior, ablation and empty condition remained byte-identical.

Use the [shared runner setup](../runner/README.md). Prepare immutable source
inputs in fresh ignored directories. `--historical` removes the shell from the
agent context for diagnostics only; it is not the causal baseline. The shell
commit pin in `prepare.py` is the merge of #864. It has the same shell bytes
used in the study. If that commit is not in the checkout, use `--shell-ref`
with a full commit containing the same bytes. Do not copy an alternate
shell into this suite.

```bash
pkg=evals/html-report
py=tmp/harbor-venv/bin/python
f=tmp/html-report-dev
"$py" "$pkg/prepare.py" --cases development --output "$f"
"$py" -m evals.runner.calibrate --study "$f/prior.toml" \
  --output tmp/html-report-calibration
model=openai-codex/gpt-6.2-sol
"$py" -m evals.runner.run --study "$f/prior.toml" --model "$model" \
  --thinking medium --max-turns 18 --trials 2 --conditions current \
  --output tmp/html-report-stage-prior
```

Repeat the preparation and calibration with `--cases confirmation` and new
output directories. Staging and calibration do not call inference. To stage
a revised skill with an exact one-instruction removal:

```bash
s=roles/common/files/config/skills/common/eval-design
"$py" "$pkg/prepare.py" --output "$f" --freeze-revision "$s/SKILL.md"
"$py" -m evals.runner.run --study "$f/revised.toml" --model "$model" \
  --thinking medium --max-turns 18 --trials 2 \
  --output tmp/html-report-stage-revised
```

After approval, add `--live` and use a new output directory. Use
`"$py" -m evals.runner.run --audit DIR` for completed runs. Keep original
unscored and failed evidence. Compare the eventual report against the final
shell before PR publication. Keep raw material in ignored `tmp/`, not Git.
