# Fresh-case confirmation results

Plan frozen in commit `15d7f8d6` before any model ran. Model
`openai/gpt-6.2-sol`, medium effort, 12 turns, three trials per case, one
run per condition. All 84 trials completed (baseline, short, without-zsh and
empty, 21 each).

Guidance inputs (first 16 hex digits of sha256): baseline `bd95ff8cd0f1eecd`
(merge base `8452a309`, fragment `24-terminal-commands.md`), candidate
`85389e7f81d9ed98` (short fragment `25-zsh-shell.md`).

## Result

Required checks: every `a_`, `b_` and `c_` check on every zsh trial, and the
control passing 3 of 3.

First grading (frozen grader): the candidate passed 17 of 18 zsh trials. One
valid answer printed a label (`make test exit code: 3`) and the grader wanted
only `3`. Review pointed out that the task allows a label and that the grader
did not check `tee`. The `pipe-status` grader was corrected, calibrated, and
every fresh trial was regraded with Harbor. Only that one trial changed
(fail to pass). The original scores stay in the HTML report beside the
regrade. The correction came after the results were seen; the label rule is a
reading of the task text, not a tuning to the answer.

| Condition | Original score | Recorded Harbor regrade |
| --- | --- | --- |
| baseline (merge-base guidance) | 0/18 | 0/18 |
| without-zsh (prior guidance, example fence `zsh`) | 0/18 | 0/18 |
| empty (no base guidance) | 0/18 | 0/18 |
| short (candidate) | 17/18 | 18/18 |
| ci-step bash control, all four conditions | 3/3 | 3/3 |

Per case, short passed 3 of 3 on all six cases after the regrade. The
`without-zsh` control shows that tagging the example fence `zsh` is not what
helped: it passed no trial. The improvement comes from the zsh fragment.

Baseline failures: the fence tag was never `zsh`, and answers failed to run in
real zsh on 14 of 18 trials (`mapfile`, `read -a`, `BASH_REMATCH`,
`PIPESTATUS`, `${var^^}` and `${!map[@]}`). `split-commas` answers also used
`<<<`. The old grader incorrectly counted these here-strings as heredocs.
The table preserves the recorded scores. The later grader changes have not
been applied to the original trials. The saved HTML omitted the 12 fresh
CI answers. Only their aggregate scores are available here.

Reassembling the frozen candidate without the zsh fragment gives the
`without.md` SHA-256 prefix `e3b345699fc8858d`. The old report hashed the
removed fragment instead. The original run directory is not available to
check the delivered bytes.

Limits: one model, one run per condition, three trials per case. The `without`
and `empty` conditions ran after the first review, with the same frozen
candidate and cases.
