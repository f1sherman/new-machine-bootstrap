# Run one stock Pi task

Can native Pi change a retry delay without changing the attempt limit? This
smoke test measures one saved configuration, not the effect of guidance.
The verifier reads the submitted INI file in a separate offline container.
It requires a regular UTF-8 file of at most 4 KiB with a literal 30-second
delay, three attempts and no extra settings. Calibration
checks the original, the repair, equivalent spacing, a changed attempt limit
and a delay calculated from the attempt limit instead of a literal value.

Use the [shared runner setup](../runner/README.md) and a clean checkout.
The live command uses the host's Pi login. Use new output paths for each run.

```sh
f=evals/stock-smoke/study.toml
python -m evals.runner.calibrate --study "$f" --stock --output tmp/stock-cal
python -m evals.runner.run --study "$f" --conditions stock --trials 1 \
  --model openai-codex/gpt-6.3-astra --thinking medium --max-turns 8 \
  --output tmp/stock-run --live
python -m evals.runner.run --audit tmp/stock-run
```

Inspect `report.json` for grades and the trial's `verifier/assessment.json`
for the file contents. A completed trial can fail a check. Audit checks the
saved evidence, not the INI file's semantics. Keep raw logs private.
