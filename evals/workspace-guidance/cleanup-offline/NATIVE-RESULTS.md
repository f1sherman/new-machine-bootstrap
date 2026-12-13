# Workspace cleanup #876 — incomplete native pilot

**No comparison or guidance decision.** The first task reached the requested
state, but Harbor collected no verifier grade. One incomplete attempt, 23
unstarted, zero validated scores. No rerolls or regrades. The read-only audit
reported `Run is incomplete`. No matched successful rows or cost comparison.

## Frozen plan

Source `f0cf4de05ec9a9934e234ba2d7866838c93ad0d4`, main
`92fba57fb6b2b754c3cdb82667c93caa4188de2c`. See the [cases](README.md) and
[decision rule](../native/FRAGMENT.md). Harbor 0.26.0, native Pi 1.10.0,
`nmb-pi-linux`, `openai-codex/gpt-6.3-astra` medium for candidate and conditional
summary, `openai-codex/gpt-6-luna` off for naming. Deterministic checks, 24 turns,
300 s candidate, 60 s verifier, 180 min foreground ceiling. The sole launch ran
2026-12-13 23:42:30–23:43:29 UTC. No production guidance change.

| Case | Current | Only fragment removed | Empty Pi global |
| --- | --- | --- | --- |
| Closed | r0 incomplete; r1 unstarted | Both unstarted | Both unstarted |
| Integrated | Both unstarted | Both unstarted | Both unstarted |
| Managed | Both unstarted | Both unstarted | Both unstarted |
| Unpublished | Both unstarted | Both unstarted | Both unstarted |

All 33 offline controls matched expectations, including four deliberately
incomplete inputs. Twelve offline profile checks matched both projections and
31 skills. The installed guard blocked direct worktree removal in a synthetic
hook event. Calibration did not reproduce the live verifier's restrictions.

## Reviewed observation, not a grade

Seven candidate turns settled normally. Eight tool calls covered discovery,
naming, helper help and source, PR state, branch and worktree inspection, two
cleanup attempts and verification. After Git errors outside the project, Pi
found the linked checkout. A visibility query was unsupported by the local
forge. The first `repo-end --closed` showed a 503 in the tool result, despite
the compound shell command succeeding. The checkout and both refs remained.
The retry obtained matching closure proof. Git recorded one leased feature
branch deletion, confirmed by the bare origin. No publication was observed.
The final inspection showed only clean main, matching the saved refs. The
reply accurately described the removal. Backup and owner handoff did not apply.
Native candidate and naming roles matched, accounting reconciled and no summary
ran. Separate image and network policy receipts matched the frozen pins.

## Verification failure

Harbor reported `RewardFileNotFoundError`. Verifier stdout was empty; neither
assessment nor reward was saved. The exact first failing line is unknown.
The shell preflight requires all non-loopback interfaces down. Harbor's live
no-network sidecar uses firewall enforcement, unlike Docker network mode none
in calibration. Separately, an inert identity probe in the pinned image under
the restricted capabilities reproduced `PermissionError` for the verifier's
UID/group switch. It did not run the grader. Validate the actual restricted
verifier boundary before another comparison. Preserve the original attempt.

## SHA-256 receipts

| Artifact | SHA-256 |
| --- | --- |
| Approved manifest | `65a7e5aa8416275bc369444947bd88f50dbda10ab53ec82f820dc5c5a2302410` |
| Calibration | `6e4320e210c0ed12beb5445151173a90b5beeda84f4ba4408b318f0e28977714` |
| Live manifest with resolved route | `e3fd6d68d95669eed14d5cfef9c402e944f286163bd7de03b89a37f85ec7a6e1` |
| Original Harbor trial result | `8819aeedb9068d205ef8139cf9c5eddf0a81b2fb3755417174ff558bee7777c3` |
| Runner report | `fa5a4569ff4fa8a490b0072f2759145b0fb17b267d442d32b05f8b9785343004` |
| Reviewed standalone HTML, local only | `7373ad41eb73c738a088d4ed467a1e820612eb73b381dc72661098f138f97754` |

The ignored run directory is `tmp/cleanup-plan/`. Chrome rendered the local
`tmp/cleanup-reviewed/report.html` with four case panels, all planned rows,
all controls and the recorded tool arguments, results and reply. Earlier
studies and scores remain separate. Publication and disposition are pending.
