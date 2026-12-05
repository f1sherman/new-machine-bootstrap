# Baseline before guidance

Can the eval-design skill lead an agent to run an eval that exposes the old
behavior before drafting an instruction? Brian needs this check so a passing
result after an edit is not mistaken for proof that the edit helped.

Two synthetic routing tasks cover a rewrite (`billing`) and a new policy file
(`returns`). The agent writes the cases and runs a local deterministic replay.
The replay replaces the inner inference loop, not the outer Pi agent. This is
workflow evidence for ordering at that boundary, not a test of a nested live
model, model diversity, external publication, or host provisioning. The
production prompt-evaluation rules are held fixed. The native skill name and
request naturally mention evals; variant labels and scores stay outside Pi.

Two additional tasks review rollout plans. Check whether the written decision
requires an observed failure before drafting, not just whether it says `revise`.
See the [results](RESULTS.md) and [pre-edit observations](BASELINE.md) for the
actual decisions and limits. In replay tasks, check the native action order
as well as the replay log, since a reverted edit would not appear in a replay
snapshot. The ablation removes just the new rule. The empty control removes
the skill, not the fixed prompt-evaluation instructions. One draw per condition
can show a concrete miss and repair, not a failure rate.

Use the shared Harbor 0.26.0 runner and its documented login and setup.
From the repository root, prepare and calibrate the original:

```sh
p=tmp/harbor-venv/bin/python
f=evals/baseline-first/prepare.py
"$p" "$f" tmp/baseline-first-original --suite review-order
s=tmp/baseline-first-original/study.toml
"$p" -m evals.runner.calibrate --study "$s" --output tmp/bf-calibration
m=openai-codex/gpt-6.2-sol
"$p" -m evals.runner.run --study "$s" --output tmp/bf-original \
  --model "$m" --thinking medium --trials 1 --conditions current --live
```

A valid failure makes the runner exit nonzero. Inspect and audit the results;
nonzero exit alone is not evidence of a behavioral failure. To compare the
revised skill against its one-rule ablation and an empty skill, run:

```sh
"$p" "$f" tmp/baseline-first-revised --suite review-order --revised
s=tmp/baseline-first-revised/study.toml
"$p" -m evals.runner.run --study "$s" --output tmp/bf-revised \
  --model "$m" --thinking medium --trials 1 --live
```

For the other plan, select `--suite review`. The development replay suites
are `--suite tasks` and `--suite existing-cases`. Use fresh output directories.
Inspect the actual `decision.txt` reason for each plan run. Both plan rounds
use the same fixture, verifier, and model settings. See the
[shared runner](../runner/README.md) for offline audit and evidence handling.
