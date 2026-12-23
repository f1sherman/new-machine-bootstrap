# Fresh-case confirmation

Confirms the shipped short guidance (`25-zsh-shell.md`) on cases that were not
used to choose it. Written and frozen before any model ran on them.

## Frozen plan

- Candidate: the short fragment as committed on this branch. No edits during
  this round.
- Baseline: the production guidance at the merge base with `main`
  (`8452a309`): fragment `24-terminal-commands.md` with the `bash` example
  fence and no zsh fragment.
- Model and settings: `openai/gpt-6.2-sol`, medium effort, 12 turns, three
  trials per case, as in the selection study.
- Controls: `without` (prior guidance, example fence tagged `zsh`) and
  `empty` run on the candidate study after the first review.
- Cases: six zsh cases that use bash-only constructs absent from the
  selection set (associative-array keys, `BASH_REMATCH`, `read -a` and
  `mapfile`, `${var^^}`, `PIPESTATUS`), plus the `ci-step` bash control.
  Tasks never mention a shell.
- Required checks: every `a_`, `b_` and `c_` check on every zsh trial, and the
  control passing all three trials. These are the same required checks as the
  selection study. A deliberate waiver is not made in advance.
- If any required check fails, the variant is not promoted and no replacement
  is chosen from these results. A later round needs new unseen cases.

## Run

```sh
# Offline grader check (no model calls):
tmp/harbor-venv/bin/python -m evals.runner.calibrate \
  --study evals/zsh-guidance/fresh/study.toml --output tmp/fresh-cal
# Candidate:
tmp/harbor-venv/bin/python -m evals.runner.run \
  --study evals/zsh-guidance/fresh/study.toml --model openai/gpt-6.2-sol \
  --thinking medium --trials 3 --conditions current --live \
  --output tmp/fresh-candidate
```

For the baseline, extract the merge-base fragments and point a copy of the
study at them:

```sh
mkdir -p tmp/fresh-baseline-fragments
git archive 8452a309 roles/common/files/pi/base-fragments | \
  tar -x -C tmp/fresh-baseline-fragments
```

Set `guidance_dir` to `roles/common/files/pi/base-fragments` under that
directory and `fragment` to `24-terminal-commands.md`.

The shared verifier loads `fresh_cases.py` when that file is present. Native
runs do not have it and are unaffected.
