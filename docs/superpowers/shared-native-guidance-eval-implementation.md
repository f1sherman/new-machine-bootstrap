# Shared native guidance runner implementation checkpoint

## Approved scope

Implement the NMB-owned native Pi Linux profile in the existing runner.
The design is commit `d23f9628`. This checkpoint narrows it to the required
capabilities. The parent owns review, inference approval, and publication.
No provider inference, deployment, push, PR, or other child is authorized.

## Data and ownership

- Guidance registry. Stable ID, exact source boundary, target, purpose record.
- Case metadata. Stable case ID, many-to-many behavior/check coverage, profile,
  and draft or migrated admission with reviewed pilot/report provenance.
- Installation profile. Source-owned global projections, discovered skills,
  support trees, extensions, pinned packages, settings, helpers, and gaps.
- Frozen run. One source commit, resource inventory, independent single-ID
  blocks, all three conditions, exact tasks/settings, image pins, and receipts.

This session is the sole writer for shared runner files. Execution stays in
Harbor and native Pi. Calibration and audit consume the same staged artifacts.
No new model loop, scheduler, or parallel controller is introduced.

## Implementation units

1. Implement metadata validation and selection. Verify cross-package and
   many-to-many behavior, explicit empty/unsupported failures, and no label leaks.
2. Export the NMB resource profile and exact condition projections. Verify both
   assembly steps, backing copies, native startup and auxiliary inference
   evidence. Stop if the real native boundary cannot meet the contract.
3. Integrate suite staging, calibration, execution admission and audit into the
   existing runner. Verify frozen matching and preservation of incomplete rows.
4. Render standalone reports from the existing HTML template. Verify original
   outputs/scores, incomplete evidence, escaping, and browser rendering offline.
5. Add the cleanup purpose record and draft migration. Update the runbook,
   runner documentation, and eval-design instructions. Admit no case without
   a reviewed complete native pilot and published report.

Before live execution, require parent approval of the actual calibration,
source/profile identities, every effective role, and the bounded frozen matrix.
Passing ablations are valid observations. Runtime guards remain installed.
No incomplete matrix supports a disposition.

## Publication correction to the design

The approved static publisher normalizes HTML. Attest the reviewed source hash,
publisher receipt, exact PR head, and readable rendered content. Do not require
hosted bytes to equal source bytes. Keep the private publication interface and
network identity out of public repository guidance. The parent publishes.

## Historical cleanup evidence

Use the original main-branch cleanup guidance. The four-case pilot recorded at
`c414fb941f83eb404a4719c1aded7469f13a9919` is incomplete and supports no removal.
Do not adopt the deletion from the still-open PR #876. Keep preserved traces
private and treat future inference as a separately approved sample.

## Implemented boundaries

The registry, profile exporter, independent blocks, frozen execution gate,
shared calibration/audit, native usage checks, and HTML renderer are implemented.
The cleanup migration is draft. Production cleanup guidance is unchanged.

Offline checks exercise cross-package and many-to-many selection, all planned
rows, exact global and canonical skill removal, mode preservation, no candidate
metadata copies, unsupported cases, interruption receipts, sandbox plan binding,
and original-score presentation. HTML escaping also preserves literal template
markers in saved outputs instead of substituting them.

Native Pi 1.9.1 was loaded in a networkless container. Its proof listed 33 skills
and 39 commands. Console proof goes to stderr in JSON mode; the reader accepts
both streams. A real blocked naming child was captured, correctly rejected as
incomplete, and the diagnostic main session ledger matched Harbor accounting.
No provider inference occurred. Successful naming usage is still a live-pilot
evidence gap. Conditional native summaries use Harbor's existing session-ledger
accounting; custom summaries, summary retries with unknown attempt usage, and
extra unaccounted native usage make the row incomplete.

Three failed frozen calibrations remain unchanged under ignored `tmp/`. The
first exposed an empty-condition-map bug in suite image selection. The second
exposed the native proof stream mismatch. The third reached the actual grader
and exposed a fixture-reset error: deleting its current directory caused Git's
remote-ref check to fail. Moving the calibrator to `/tmp` before resetting the
fixture passed all five constructions against the unchanged actual grader.
Each repair gets a fresh committed plan. Final calibration and browser checks
are recorded below after that fresh run.

Calibration at `a09607f7` completed successfully: profile/task/sidecar images,
33 native skills, 39 commands, blocked-child capture, Harbor ledger agreement,
and all five actual-grader constructions. Its three behavioral rows remain
unstarted. Offline Chrome rendering then exposed a report omission: the purpose
record and its coverage gaps were not visible. The renderer now includes that
frozen record instead of presenting provenance as the case purpose. A fresh
plan will bind this final reporting change.

## Prior offline handoff

The final frozen plan is `tmp/shared-native-stage-5/manifest.json`, from source
`6f0e7ee8682108c4261e0bea88a61e93daf78682`. Its calibration is complete.
Controller bytes, frozen inputs/modes, task hashes, and calibration evidence
were checked again after calibration. No approval or job directory exists.
The plan has one case, three conditions, one repetition, and 12 model turns per
trial. Candidate and conditional summary roles are `openai/gpt-6.1-sol` at
`medium`; the naming role is `openai/gpt-6-luna` at `off`.

Verified evidence stays private under ignored `tmp/`:

| Evidence | Path |
| --- | --- |
| Full offline calibration and five actual-grader constructions | `shared-native-stage-5/calibration.json` |
| Native global current/without/empty; skill-body loader canary with preserved advertisement and true empty control | `native-projection-proof/proof.json` |
| Complete/incomplete synthetic renderer fixtures and actual unstarted report in offline Chrome | `html-report-proof-final/browser-proof.json` |
| Actual standalone preview, including purpose and unmeasured coverage | `html-report-proof-final/actual-unstarted/report.html` |
| Six unchanged schema 1 studies, 17 cases, 51 rows | `legacy-compatibility-final/proof.json` |
| 21 runner/controller tests | `implementation-tests/all-tests-final.txt` |
| Existing hook races/Git parsing; JSON capture and text-mode error parity | `implementation-tests/managed-hooks-final.txt`, `implementation-tests/child-evidence-final.txt` |
| Frozen plan, role, and calibration hash verification | `implementation-tests/final-plan-verification.txt` |

All six native resource probes had zero network attempts. Current and
without-body skill probes loaded 33 skills and 39 commands. The true empty
skill control loaded 32 skills and 38 commands. This is loader evidence, not
behavioral evidence. Chrome ran offline with no remote requests or scripts.
It checked collapsed defaults, expanded readable output, escaped HTML and literal
template markers, original scores, coverage gaps, and no horizontal overflow.
The built runtime reports Pi 1.9.1. No owned test container remains; images and
all failed realizations are retained.

Self-review and deslop review are complete. Parent independent review remains
required. No successful provider inference, candidate workflow, naming outcome,
or native summary inference was run. The three actual behavioral rows remain
unstarted. The cleanup migration is still draft; no guidance disposition or
streak advancement follows. Parent review of the code, actual calibration, and
exact bounded plan is required before inference. The parent owns later pilot
acceptance, disclosure review, publication, and durable evidence preservation
before any authorized worktree retirement. Nothing was deployed, provisioned,
pushed, published, merged, or scheduled. No source workspace or retained
evidence was removed.

## Corrected candidate policy

Parent review corrected the proposed candidate policy to the latest Sol in the
native coding workflow: `openai-codex/gpt-6.2-sol` at `medium`. Plan 5 is retained
but is superseded for pilot approval. No prior behavioral row was executed.
The refreshed plan is `tmp/shared-native-stage-6/manifest.json`; its source
commit, exact role objects, inputs, calibration observations, and hashes are
recorded there and in its calibration artifact.

Candidate and conditional native-summary roles are separately pinned to
`openai-codex/gpt-6.2-sol` at `medium`. Session naming is separately pinned to
`openai-codex/gpt-6-luna` at its unchanged native default `off`. Native Pi's model
registry found both exact models in the built image without network attempts
or inference. It maps Sol `medium` to `medium` and Luna `off` to `none`.
The proof is `tmp/codex-candidate-refresh/native-catalog.json`, with raw streams
beside it. This proves installed catalog availability, not account entitlement
or successful provider access. Runtime guards were not changed.

Live execution still needs parent approval of the exact refreshed calibration
and three-row plan, plus a working native Codex login with an access-only
credential valid for at least 1,200 seconds. The child does not inspect, refresh,
or copy a real credential. Successful naming and summary inference remain
unverified. Prior stages, failed calibrations, and images remain retained.

## Authorized pilot outcome (2026-12-12)

The parent subsequently approved the exact stage-6 source, manifest and
calibration. The current row made real native Codex requests, then its 12-turn
guard stopped it before a final reply. The runner preserved the incomplete row
and stopped; without and empty remain unstarted. Native Sol at `medium` and one
native Luna naming call at `off` were observed. Summary inference was not.

The [pilot record](shared-native-guidance-eval-pilot-results.md) supersedes the
pre-launch status above. It records original unvalidated checks, private evidence
paths, readable standalone HTML and the remaining proof. No draw was rerolled;
no budget or runtime guard was changed. The report-only follow-up displays native
settlement and frozen execution limits. Migration remains draft. No publication,
PR, push, deployment or workspace/evidence cleanup was performed.

## Changed-limit stage-7 outcome (2026-12-12)

The parent approved the separate 24-turn, 300-second matrix at `d9415fd4`.
Current and without produced final main replies. Without's naming child was
killed without final usage, so collection stopped and empty remains unstarted.
The [stage-7 result](shared-native-guidance-infrastructure-stage-7-results.md)
records original scores, the verified-bundle limitation, private evidence and
browser-checked HTML. Stage 6 remains unchanged. Full native runner delivery
and migration admission remain unverified; no retry or disposition follows.

## Separate task/cost stage-9 outcome (2026-12-12)

After approving the task/cost contract and its offline calibration, the parent
approved exactly one new stage-9 matrix at `0c631b70`. All three rows collected
and audited successfully, with original checks current 0/1/1, without 1/1/1 and
empty 0/1/1. The command's nonzero exit reports current's valid zero grade, not
an infrastructure failure. All naming calls completed with known usage; no
passing matched current pair exists, so no cost comparison follows.

The [stage-9 result](shared-native-guidance-infrastructure-stage-9-results.md)
records the complete bounded infrastructure proof and exact private HTML path.
It distinguishes current's verified but uncaptured home bundle, without's
preservation-only pass without removal, and empty's removal without an observed
backup. Original grading is unchanged. Summary inference remains unexercised.
Historical attempts remain intact; migration stays draft. The parent owns
acceptance, durable private evidence storage and publication. No disposition,
case admission, PR, push, deployment or evidence cleanup follows automatically.
