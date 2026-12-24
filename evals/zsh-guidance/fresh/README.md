# Fresh-case confirmation

Test the short guidance (`25-zsh-shell.md`) separately from the selection set.
Reuse these cases for regression checks. Freeze new unseen cases for a new
confirmation after tuning.

## Frozen plan

- Candidate: freeze the short fragment for the whole round.
- Baseline: prior guidance with a Bash example fence in `24-terminal-commands.md`
  and no zsh fragment. Verify all other guidance matches the candidate.
- Use the same effective target model and reasoning effort as the selection
  study, 12 turns and three trials per case.
- Controls: `without` (remove the short fragment but keep the zsh fence) and
  `empty` (no base guidance).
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
# Candidate and controls: set MODEL and THINKING for the target first.
tmp/harbor-venv/bin/python -m evals.runner.run \
  --study evals/zsh-guidance/fresh/study.toml \
  --model "${MODEL:?}" --thinking "${THINKING:?}" --trials 3 --live \
  --output tmp/fresh-candidate
```

For the baseline, make a temporary copy of the study under ignored `tmp/`.
Resolve its relative paths against the original study directory. Set
`guidance_ref` to the verified full baseline commit and `fragment` to
`24-terminal-commands.md`. Run that study with `--conditions current` and a
separate output directory.

The shared verifier loads `fresh_cases.py` when that file is present. Native
runs do not have it and are unaffected.
