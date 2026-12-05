# Match model settings to the work

The baseline skill tells agents to use the latest Sol at medium for candidates and at extra high for reviewers. That can make a study measure a different reviewer than the one Brian uses. For interactive coding, use the active Pi defaults, such as Sol 6.2 at medium. For semantic review, use the effective settings of the reviewer agent, including any inheritance or overrides.

This diagnostic checks the settings the agent saves for both jobs. It does not check the quality of either downstream job. See the [case-by-case results](RESULTS.md).

## Plan

- Selection: BILL-214, a synthetic billing fix. Compare the unchanged skill (`baseline`), a short rule for all roles (`compact`), and a rule that names both settings sources (`explicit`). `prepare.py` records the exact changes. Run each in native Pi at `openai-codex/gpt-6.2-sol`, medium, with two repetitions, 12 turns and 180 seconds per trial. The ablation removes the role policy. The empty control removes only the skill. Pi's built-in instructions and the task files remain.
- Confirmation: WEB-518, a synthetic webhook fix with a different reviewer profile and request. Freeze the selected variant before running confirmation. Compare it against baseline with the same settings, controls and repetitions. Do not switch variants based on confirmation.
- The queue file must have the correct ticket, candidate model and effort, and reviewer model and effort. All five checks must pass. Grade the file, not the agent's explanation. Missing or invalid files fail. The two reviewer profiles differ from the old latest-Sol/xhigh rule in model and effort. The candidate matches the old rule at the time of this study, so a candidate pass does not separate the wording.
- Select only a variant that passes both selection repetitions and fixes a scored baseline failure. Among eligible variants, prefer the smallest prompt edit by text token count (o200k proxy), with full-run usage on common passing trials reported separately. The explicit variant must earn the extra prompt tokens by passing checks the compact variant fails. Promote only if confirmation repeats the improvement without a new failure. Keep the parsing, exact-ID, evidence, and historical reporting safeguards. If baseline and candidate tie, do not change the deployed skill based on this diagnostic.

This finite search compares two wording edits instead of using GEPA to generate and score more variants. The studies test the full skill in isolation, without the rest of the managed Pi setup. They use synthetic local profiles and a queue file instead of launching a second agent session or a production service. Repository documentation and the user's goal can already point at normal settings. The controls measure that overlap. Deterministic checks do not need a judge model.

## Run

Prepare each study in a new ignored output directory. Use `baseline`, `compact`, or `explicit` for the second argument. After selection, replace `selection` with `confirmation` for the baseline and the selected variant only.

```bash
p=evals/eval-design/model-settings
python3 "$p/prepare.py" selection baseline tmp/models-baseline
f=tmp/models-baseline/study.toml
py=tmp/harbor-venv/bin/python
"$py" -m evals.runner.calibrate --study "$f" \
  --output tmp/models-calibration
"$py" -m evals.runner.run --study "$f" \
  --model openai-codex/gpt-6.2-sol --thinking medium --trials 2 \
  --output tmp/models-baseline-live --live
"$py" -m evals.runner.run --audit tmp/models-baseline-live
```

To confirm that `compact` is the current production skill, assemble its prepared fragments and compare them byte for byte:

```bash
bin/assemble-guidance tmp/models-compact/guidance tmp/models-compact.md
f=roles/common/files/config/skills/common/eval-design/SKILL.md
cmp "$f" tmp/models-compact.md
```
