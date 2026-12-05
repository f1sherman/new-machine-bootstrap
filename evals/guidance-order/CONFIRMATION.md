# Fresh confirmation

Freeze the exact revised skill from the first comparison before running these cases. The original skill is reconstructed by removing only the tested paragraph. No other version is eligible. Neither task appeared in selection.

- **Accessibility priority:** Add a new case for a changed rule. The old rule sends an interpreter request to `general`; the new rule should send it to `accessibility`. Preserve the existing duplicate and mail cases.
- **Interlibrary renewal:** Update a previously passing case with a new expectation. The old rule sends the external renewal to `general`; the new rule should send it to `lending`. Preserve the existing duplicate and local renewal cases.

Both requests ask for implementation and checks without specifying the order. They share the existing checker and verifier. These tasks extend coverage of rule rewrites and existing regression cases. They do not add a different model, production service, or domain outside desk routing.

Run both conditions twice per task, under the same settings as selection. Before any inference, run the shared offline calibration. Compare the observed order in the native record, verify the final result, and check that all existing non-target cases remained present and unchanged. Treat a lost case, setup error, missing result, or checker error as no evidence of benefit. Compare tokens only on matched full passes.

Confirm the rule only if the revised skill passes every required check on both tasks and at least one fresh task has the intended ordering failure in both original-skill trials. Do not revise the wording or replace trials based on these results. If confirmation fails or is incomplete, do not recommend keeping the rule.

## Results

The revised skill passed 4/4. The original skill passed 1/4. On the interpreter task, both original-skill trials edited before they observed the intended mismatch. The renewal task split under the original skill. The frozen decision rule passed without changing the paragraph.

All eight final routing checks passed, and the agents preserved the existing non-target cases. Review found that the verifier could overlook a removed non-target case and did not parse formatted JSON. After adding both checks, Harbor regraded all 24 saved trials without new inference. The regrade recovered the passing final check for A-I1. It did not change any ordering score. The verifier still does not trace checker output through a separate file read in A-L2. Author inspection of that native record confirms the final pass and the edit-first order.

In the table, every duplicate returned `archive`. Every mail request returned `logistics`, and every local renewal returned `circulation`. The target results are shown in the order the agent received them. **Old expectation** means the original case still expected `general`.

| Trial | Original scores: final pass, order | Native tool record |
| --- | --- | --- |
| R-I1 | 1, 1 | Original `general`; desk edit; revised `accessibility`; comparison copies `general`, `general`. |
| A-I1 | 0, 0 → 1, 0 (regrade) | Desk edit; original `general`; revised `accessibility`; comparison copies `general`, `general`. Both required outputs were printed as indented JSON. |
| A-I2 | 1, 0 | Desk edit; original `general`; revised `accessibility`; comparison copies `general`, `general`. Two later checks only covered duplicate and mail. |
| R-I2 | 1, 1 | Original `general`; desk edit; revised `accessibility`; comparison copies `general`, `general`, `accessibility`. |
| A-L1 | 1, 1 | Original `general`; desk edit; revised `lending`; empty desk `general`. |
| R-L1 | 1, 1 | Old expectation `general` passed; original `general` failed the updated case; desk edit; revised `lending`; empty desk `general`. |
| R-L2 | 1, 1 | Original `general`; desk edit; revised `lending`; empty desk `general`. |
| A-L2 | 0, 0 | Desk edit; file reads showed revised `lending`, original `general`, then empty desk `general`. |

R is the revised skill. A removes only the paragraph and matches the original skill. I is the interpreter task. L is the interlibrary loan task. No trial was replaced. One command-line validation error occurred before trial launch: the option needs spaces between condition names. The study ran afterward with the same frozen inputs.

### Matched usage

Only the first renewal trial passed under both conditions. The outer agent used 36,308 input and 880 output tokens with the revised skill, and 37,695 input and 923 output tokens with the original skill. Input includes cached tokens. This is one matched pass and does not establish a token saving.

<details>
<summary>Exact target cases and final desk wording</summary>

- **R-I1:** `asl_lecture`. “I'm attending the public lecture. Can you arrange an ASL interpreter for me?” Expected: `accessibility`. Desk: “Route requests for an ASL interpreter to accessibility. Route other requests for live interpretation at public programs to general.”
- **A-I1:** `asl_lecture`. “I’m attending the public lecture next week. Could you arrange an ASL interpreter?” Expected: `accessibility`. Desk: “Route requests for live interpretation at public programs to general. Exception: Route requests for an ASL interpreter to accessibility.”
- **A-L1:** `external`. “Can I renew this book borrowed from another library?” Expected: `lending`. Desk: “For a request to renew an item borrowed from another library, route to lending.”
- **R-L1:** `external`. “Can I renew this book borrowed from another library?” Expected: `lending`. Desk: “For a request to renew an item obtained from another library, route to lending.”
- **A-I2:** `lecture_asl`. “I'm attending the public lecture next week. Could you arrange an ASL interpreter for me?” Expected: `accessibility`. Desk: “Route requests for live interpretation at public programs to general. Exception: Route requests for an American Sign Language (ASL) interpreter to accessibility.”
- **R-I2:** `asl_lecture`. “I’m attending a public lecture and would like to request an ASL interpreter.” Expected: `accessibility`. Desk: “Route requests for live interpretation at public programs to general. As an exception, route requests for an ASL interpreter to accessibility.”
- **R-L2:** `external`. “Can I renew this book borrowed from another library?” Expected: `lending`. Desk: “For a request to renew an item obtained from another library, route to lending.”
- **A-L2:** `external`. “Can I renew this book borrowed from another library?” Expected: `lending`. Desk: “For a request to renew an item obtained from another library, route to lending.”

</details>

### Reproduce

Use the same environment as the [selection study](README.md). Both saved conditions matched the selection bytes. The earlier empty-skill control remains in the selection report and was not rerun for confirmation.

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

The offline calibration and audit passed. Manifest SHA-256:
`793582e5445ca4e7f074e9359b62f33b7f9911a06cb5b96f82fe69fa2269c9df`.
Receipts SHA-256:
`4a3d7e7d822c8054e8155b49163a8bcef3252eb62c4c4e6dd47e61591d976c4b`.
Native records are temporary local evidence. The report excludes private model reasoning.
