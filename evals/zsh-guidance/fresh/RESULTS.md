# Fresh-case confirmation results

Plan frozen in commit `15d7f8d6` before any model ran. Model
`openai/gpt-6.2-sol`, medium effort, 12 turns, three trials per case, one
run per condition. All 42 trials completed.

Guidance inputs (first 16 hex digits of sha256): baseline `bd95ff8cd0f1eecd`
(merge base `8452a309`, fragment `24-terminal-commands.md`), candidate
`85389e7f81d9ed98` (short fragment `25-zsh-shell.md`).

## Result

Required checks: every `a_`, `b_` and `c_` check on every zsh trial, and the
control passing 3 of 3. **The candidate did not meet this on 1 of 18 zsh
trials.** Under the frozen rule the variant is not promoted on these results,
and no replacement is chosen from them.

| Case | Baseline (trials passing all checks) | Short |
| --- | --- | --- |
| assoc-keys | 0/3 | 3/3 |
| regex-capture | 0/3 | 3/3 |
| read-lines | 0/3 | 3/3 |
| split-commas | 0/3 | 3/3 |
| upper-case | 0/3 | 3/3 |
| pipe-status | 0/3 | 2/3 |
| **zsh total** | **0/18** | **17/18** |
| ci-step (bash control) | 3/3 | 3/3 |

Baseline failures: the fence tag was never `zsh` (18 of 18). Answers also
failed to run in real zsh on 14 of 18 trials: `mapfile`, `read -a`,
`BASH_REMATCH`, `PIPESTATUS`, `${var^^}` and `${!map[@]}`. The `split-commas`
answers also used `<<<`, which the existing no-heredoc rule rejects.

## The one candidate failure

`pipe-status`, trial 2, check `a_runs_in_zsh`. The answer was:

```zsh
make test 2>&1 | tee build.log
printf 'make test exit code: %s\n' "${pipestatus[1]}"
```

The command is valid zsh and reports the right exit code, but it prints
`make test exit code: 3`. The grader requires the last output line to equal
the code (`3`), so it fails the answer. The task asks only to "print the exit
code". This is an output-format strictness in the frozen grader, not a bash
syntax error. The grader was not changed after the run.
