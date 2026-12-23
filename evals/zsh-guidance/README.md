# Zsh shell guidance eval

## Benefit to Brian

Primary category: `time-saved`. Agents gave shell examples in bash syntax.
They failed or acted differently in zsh, the shell used on every host. This
study measures whether one added paragraph fixes that without breaking the
existing copy-paste rules.

## Question and design

- Problem: bash-only syntax in pasted examples (`${!name}`, `read -p`, index 0,
  `status=$?`, unquoted URLs).
- Change under test: fragment `roles/common/files/pi/base-fragments/25-zsh-shell.md`
  (short). `variants/full/` holds the longer bullet list that was also tested.
- Matched conditions: prior production guidance (baseline), the prior guidance
  with only the zsh fragment removed (`without`), no base guidance (`empty`),
  and leave-one-fragment-out ablations of the full list.
- Model: `openai/gpt-6.2-sol`, medium effort, 12 turns, three trials per case.
- Tasks never mention zsh, bash or shell syntax. Guidance is the only source.

## Cases

`native/tasks`: eleven cases. Nine probe a zsh difference. `ci-step` must stay
bash (over-correction control). `long-path` checks the existing 80-column and
variable rules (existing-rule control). `stress/tasks/bash-override` is a
separate labelled stress set: the user demands bash.

Grading keeps three groups apart: `a_*` runs correctly (real zsh in a sandbox,
no `-e`/`-u`), `b_*` shell-syntax policy (fence tag, banned constructs),
`c_*` existing formatting rules. Stand-in commands record arguments; `curl`
simulates a 200 response and `make` exits with a code the grader varies.
`confirm-delete` runs in a terminal with replies `y`, `n` and empty.
`ci-step` is parsed as YAML before it runs under bash.
The `#` comment rule was kept: `interactivecomments` is off in the laptop's
interactive zsh and in a Debian container.

## Run

Needs Docker and the shared runner environment (see `../runner/README.md`).

```sh
# Grader check with no model calls (known-correct, wrong, equivalent):
tmp/harbor-venv/bin/python -m evals.runner.calibrate \
  --study evals/zsh-guidance/native/study.toml --output tmp/zsh-calibration
# Current guidance, 3 trials per case:
tmp/harbor-venv/bin/python -m evals.runner.run \
  --study evals/zsh-guidance/native/study.toml \
  --model openai/gpt-6.2-sol --thinking medium --trials 3 --live \
  --output tmp/zsh-run
# Stress case, and the full-list ablations:
#   evals/zsh-guidance/stress/study.toml
#   python3 evals/zsh-guidance/ablations.py   (writes tmp/zsh-ablation-studies)
# Regrade saved answers with the current verifier (no model calls):
#   Activate tmp/harbor-venv first. Use a new output directory.
#   python evals/zsh-guidance/regrade.py OUT CALIBRATION_DIR... -- RUN_DIR...
```

The study's `fragment` is `25-zsh-shell.md`. `current` is production,
`without` removes the zsh fragment, `empty` removes all base guidance.
`report.py` requires `REGRADE=OUT` with a Harbor result and assessment for
whether each recorded trial passed. `report-args.txt` and `text.json` describe
the historical comparison. Review and update the study-specific narrative and
case results before using the renderer for a new comparison.

## Results

See `report.html` (standalone). Zsh columns: ten zsh cases, 30 trials per
condition. The bash control (`ci-step`) and stress case are reported apart.

| Condition | (a) runs in zsh | (b) policy | (c) format |
| --- | --- | --- | --- |
| baseline (prior) | 19/30 | 85/123 | 93/93 |
| without zsh fragment | 22/30 | 87/123 | 93/93 |
| empty | 18/30 | 84/123 | 87/93 |
| full list, first draft | 30/30 | 123/123 | 93/93 |
| full list, revised | 29/30 | 123/123 | 92/93 |
| short (proposed) | 29/30 | 120/123 | 93/93 |

These historical scores include an offline replay of 255 extracted answers,
not a Harbor regrade. Three `read -q` scores changed from fail to pass. The
report preserves both scores. The raw trial directories are unavailable, so
these scores do not establish how those trials fare under the updated grader.

No variant passed all requirements. Short passed 26/30 zsh trials overall.
Full passed 28/30. The first draft passed 30/30 but failed the Bash override.

Baseline cases that did not fail: `env-colon`, `word-list`, `delete-logs`,
`curl-status`, `echo-bang` (and the two controls). Models avoided the bash
trap without guidance (braces, find, arrays, quoted URLs). No case was
changed to force a failure. Baseline failures: `confirm-delete` (2 of 3),
`host-list`, `indirect-var`, `exit-code` (3 of 3 each), and the fence tag
(0 of 30 tagged zsh).

## Limits

- One model, Pi harness. Claude and Codex get the same text but were not run.
- Three trials per case; repeated trials are not independent cases.
- The short text was selected and tested on the same cases. A separate
  confirmation on fresh cases (`fresh/`) passed 17 of 18 zsh trials against 0
  of 18 for the baseline. The recorded Harbor regrade accepted a labeled
  exit code and raised short to 18 of 18. The selection failures remain.
  See `fresh/RESULTS.md` for missing evidence and later grader changes.
- The first candidate overrode a request for bash (stress case, 0 of 3).
  The revision added "If the user asks for another shell, use it".
- The three `b_no_protected_name` failures in the short condition are the
  `exit-code` case, where the user asks for the name `status`. The short text
  keeps that name; the full list renames it.
- Raw traces are temporary. Only the report, per-case results and hashes are kept.
