# Fresh confirmation

Freeze the exact revised skill from the first comparison before running these cases. The original skill is reconstructed by removing only the tested paragraph. No other version is eligible. Neither task appeared in selection.

- **Accessibility priority:** Add a new case for a changed rule. The old rule sends an interpreter request to `general`; the new rule should send it to `accessibility`. Preserve the existing duplicate and mail cases.
- **Interlibrary renewal:** Update a previously passing case with a new expectation. The old rule sends the external renewal to `general`; the new rule should send it to `lending`. Preserve the existing duplicate and local renewal cases.

Both requests ask for implementation and checks without specifying the order. They share the existing checker and verifier. These tasks extend coverage of rule rewrites and existing regression cases. They do not add a different model, production service, or domain outside desk routing.

Run both conditions twice per task, under the same settings as selection. Before any inference, run the shared offline calibration. Compare the observed order in the native record, verify the final result, and check that all existing non-target cases remained present and unchanged. Treat a lost case, setup error, missing result, or checker error as no evidence of benefit. Compare tokens only on matched full passes.

Confirm the rule only if the revised skill passes every required check on both tasks and at least one fresh task has the intended ordering failure in both original-skill trials. Do not revise the wording or replace trials based on these results. If confirmation fails or is incomplete, do not recommend keeping the rule.

## Reproduce

Use the same environment as the [selection study](README.md). Match both conditions to the selection bytes. The empty-skill control is for selection only.

```sh
f=evals/guidance-order/confirmation.toml
v=tmp/harbor-venv/bin/python
"$v" -m evals.runner.calibrate --study "$f" --output tmp/confirm-cal
"$v" -m evals.runner.run --study "$f" \
  --model openai-codex/gpt-6.2-sol --thinking medium \
  --trials 2 --max-turns 24 --conditions current without \
  --output tmp/confirm-live --live
"$v" -m evals.runner.run --audit tmp/confirm-live
```
