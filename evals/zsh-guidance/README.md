# Zsh shell guidance eval

## Question and design

Does a short zsh default help Brian paste shell commands without rewriting Bash
syntax or breaking the existing copy-paste rules? Compare the production
`25-zsh-shell.md` fragment (`short`) with the prior guidance (`baseline`),
removal of that fragment (`without`), no base guidance (`empty`) and the
longer version with `variants/full/` added (`full`). Test the full version
with one fragment removed at a time. Follow the [matched baseline rules](../README.md)
and freeze the settings before generation.

## Cases and criteria

`native/tasks` contains nine zsh differences and two controls. `ci-step` must
stay Bash. `long-path` checks the existing 80-column and variable rules.
The separate `stress/tasks/bash-override` case explicitly requests Bash.
Keep the [fresh confirmation plan](fresh/README.md) separate from selection.

Require every applicable check on every trial. Report zsh execution (`a_*`),
shell policy (`b_*`) and formatting (`c_*`) separately from the Bash controls.
The sandbox runs real zsh without `-e` or `-u`. Stand-in commands record
arguments, `curl` simulates a 200 response and `make` exits with a code the
grader varies. `confirm-delete` runs in a terminal with `y`, `n`, `N`, empty and invalid
replies. The grader parses `ci-step` as YAML before running it under Bash.

## Run

Use Docker and the [shared runner environment](../runner/README.md) from the
repository root. Set `MODEL` and `THINKING` to the effective target model and
reasoning effort. Keep all run-specific files in a new ignored output directory.

```sh
tmp/harbor-venv/bin/python -m evals.runner.calibrate \
  --study evals/zsh-guidance/native/study.toml --output tmp/zsh-calibration
# Authorized live runs only:
tmp/harbor-venv/bin/python -m evals.runner.run \
  --study evals/zsh-guidance/native/study.toml \
  --model "${MODEL:?}" --thinking "${THINKING:?}" --trials 3 --live \
  --output tmp/zsh-run
```

Use `stress/study.toml` for the Bash override. Run `python3 evals/zsh-guidance/ablations.py`
to stage the full version and ablations under `tmp/zsh-ablation-studies`.
Use separate outputs and the same settings for each comparison.

## Render a new comparison without inference

Activate the runner environment. Regrade saved answers with the current
verifier using `python evals/zsh-guidance/regrade.py OUT CALIBRATION_DIR... -- RUN_DIR...`.
Supply the resulting directory, a reviewed narrative and one or more
`[SET:]LABEL=RUN:CONDITION` arguments. For example:

```sh
python evals/zsh-guidance/report.py --regrade tmp/zsh-regrade \
  --narrative tmp/zsh-run/narrative.json tmp/zsh-report.html \
  short=tmp/zsh-run:current without=tmp/zsh-run:without empty=tmp/zsh-run:empty
```

Use `fresh:` and `stress:` prefixes for separate tables. Use `ablate-` labels
for full-list removals and `full` and `short` for matched cost comparisons.
The renderer reads model, effort and turn limit from the run manifests.

Build the narrative JSON from this comparison only. Use these fields:

- `title`, `fresh_caption` and `wording` (condition names mapped to exact text).
- `values`: `TAKEAWAY`, `PURPOSE`, `ENVIRONMENT`, `GRADING`, `OVERALL_PASS_RULE`,
  `COST_SUMMARY`, `COST_CAPTION`, `RESULTS_SUMMARY`, `RESULTS_CAPTION`,
  `GRADER_ERRORS`, `OTHER_INCOMPLETE_RUNS`, `DECISION`. Use `{PAIRS}` in cost
  fields and `{COST_SENTENCE}` in the decision for calculated comparisons.
- `rounds`: a list of objects with `ROUND_NAME` and `ROUND_DESCRIPTION`.
- `cases`: group case IDs by set (`main`, `fresh`, `stress`). Each entry, such
  as `cases.fresh.ci-step`, has `kind`, `purpose`, `grading` and `result`.
- `next_steps`: a list of objects with `AFFECTED_CHECKS_AND_RUNS`,
  `OBSERVED_PROBLEM`, `RECOMMENDED_ACTION` and `SUCCESS_EVIDENCE`.

Verify the standalone HTML against the saved answers and publish it as described
in [the eval guide](../README.md). Keep historical results out of Git.
