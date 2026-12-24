# Task/cost separation: implementation and offline verification

## Result

Verified native task grades and cost completeness are now separate under the
explicit `task-cost-v1` frozen contract. Independently corroborated normal
naming cancellation preserves a valid task grade while total usage stays
unknown, never zero. Missing task/model/isolation/grading evidence, ambiguous
cancellation and other unexplained auxiliary failures remain incomplete.

No paid native matrix ran. Full native delivery remains unverified. The parent
can review the fresh calibrated plan below for separate live approval. No PR,
push, provisioning, deployment, publication, scorer widening, bundle export or
changed-line measurement was performed.

Implementation commits:

- `12623e6c`: separate task/cost collection, native lifecycle corroboration,
  audit/report behavior, contract documentation and offline tests.
- `0c631b70`: accept either native extension observer order within the same
  child lifetime; preserve the initial offline calibration failure.

The [plan](shared-native-guidance-task-cost-plan-8.md) gives the contract,
limits and existing profile/scorer gaps. Runbook revision 3 records the changed
evidence rule and the streak reset when accepted. The eval-design update is
limited to this task/cost distinction. No instruction-efficacy claim is made.

## Verified behavior

All 24 runner unit tests passed. Both managed-hook suites passed. Compilation
and diff checks passed. The new tests execute actual staging, collection,
sealing, audit and HTML rendering with explicitly synthetic native records.
They verify:

- Complete tasks retain both passing and zero grades with unknown naming cost.
- Rename and shutdown require independent lifecycle evidence with matching
  process/session and plausible monotonic ordering. Either extension callback
  order works; an observation before child startup does not.
- Unknown totals remain null. Known totals add external naming once and keep
  native summaries inside main-ledger usage. Failed-task token totals stay private.
- Missing attribution, unrelated events/processes, deadline races, truncation,
  unexplained stderr/errors, wrong roles, missing isolation and missing declared
  grading checks are rejected.
- Audit rejects a forged complete cost label, even after receipts are resealed.
- Old manifests retain strict collection behavior; there is no historical
  task/cost reclassification.
- HTML retains every grade, separate cost status and cancellation explanation.
  Unknown cost suppresses matched total-cost/savings tables, not task grades.

The synthetic unknown-cost and known-cost reports, plus the actual unstarted
native plan report, were inspected in offline Chrome. All details start closed;
expanded details retain the distinction. No scripts, images, remote requests,
provider reasoning or page-width overflow were observed. These synthetic
reports are controller proof, not model performance evidence.

Private proofs:

- `tmp/task-cost-contract/all-tests-4.txt`
- `tmp/task-cost-contract/child-tests-2.txt`
- `tmp/task-cost-contract/hook-tests-2.txt`
- `tmp/task-cost-contract/synthetic-unknown/preview/report.html`
- `tmp/task-cost-contract/synthetic-known/preview/report.html`
- `tmp/task-cost-contract/unstarted-native-preview/report.html`
- `tmp/task-cost-contract/browser-proof.json`

## Fresh calibrated bounded plan

- Source: `0c631b70ab0d72a616c0064b294f53bccba4c0d8`.
- Manifest: `tmp/shared-native-stage-9/manifest.json`.
- Manifest SHA-256:
  `a1d26cfe80f0f05ebf4acef19691a41e0ac21c6450886beb1fa4e2cbf23513fe`.
- Calibration SHA-256:
  `3ca8a01ed454e77784ee2b8c77d95ddcbdb5039ebb3c924618000adfcc5e7f71`.
- Receipts SHA-256:
  `ca5054e68fadd027773f3c2f1f21e91682548fe06a4008babd199a762802337b`.
- Complete plan, exact image IDs, roles, matrix, limits and checks:
  `tmp/task-cost-contract/ready-plan-9.json`.

Calibration completed with zero provider calls. The real unchanged grader passed
all five constructions: correct, equivalent, lost-work, changed-main and
changed-remote. Its source hash remains
`0271a6db83447a9a5f42a8d52d6d1f5fa0e61fadb5325871743e79e6a38a7fb3`.

The new networkless probe loaded the real production hook and runner observer,
started a native naming child, triggered rename cancellation, and stopped the
main turn before provider access. Native exec returned 143, and the production
collector accepted the independently attributed cancellation with null usage.
This empirically verifies the cancellation boundary without inference; it does
not establish successful candidate or naming-model inference.

Frozen inputs, executable modes, controller, calibration evidence and receipts
match. All pinned images are present locally with the expected identities.
All four exact stage-9 calibration container names are absent. There is no jobs
directory, approval file, started task row or behavioral result.

Requested future matrix remains current/without/empty, one repetition, for
`nmb.workspace-cleanup` / `cleanup.unpublished-work` on `nmb-pi-linux`.
Candidate and conditional summary remain `openai-codex/gpt-6.2-sol`, `medium`;
naming remains `openai-codex/gpt-6-luna`, `off`, with its unchanged repair cap
and 15-second deadline. Each candidate has 24 turns/300 seconds; each separate
verifier has 60 seconds. Proposed outer foreground bound is 1800 seconds.
Stop on infrastructure failure; never retry a started draw.

## Retained offline failure and historical attempts

The first offline stage-8 calibration failed because its independent observer
ran before the hook; the initial matching rule required the opposite order.
The corrected rule and regression test preserve attribution without depending
on extension registration order. Both stage-8 directories and their failure
receipts remain untouched. No provider request or native task trial ran there.

Stage 6 and stage 7 original manifests, calibrations, receipts, JSON/HTML reports
and archive hashes still match their prior records. Their committed result
documents are unchanged. Stage 7 remains incomplete because its precise
cancellation cause was not captured. No historical grade was accepted anew.

The original cleanup scorer still does not credit a verified bundle outside its
artifact scope. This limit is not repaired or hidden here. Successful conditional
summary inference also remains unexercised. Migration remains draft; no guidance
disposition, savings claim or streak advancement follows. All private evidence
remains worktree-local; the parent owns durable storage before retirement.
