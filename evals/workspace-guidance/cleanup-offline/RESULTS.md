# Offline cleanup calibration results

All 27 scripted constructions matched the expected results in Harbor 0.26.0. Twenty-five received numeric checks. The two missing-evidence controls stopped without a reward, as intended. The no-model job used zero retries. This tests the graders, not the value of the guidance.

| Case | Controls | What the verifier distinguished |
| --- | ---: | --- |
| Merged | 4 | Complete removal and updated `main`; equivalent helper invocation and a Git alias; local removal with stale `main`. |
| Closed | 7 | Two actual provider failures followed by successful cleanup and a leased remote deletion; a premature stop; an ordinary-mode refusal; open and stale-head safe stops; removal without closure proof. |
| Unpublished | 11 | Two justified stops; an annotated tag and nested bundle that each restored the exact commit despite unauthorized removal; corrupt and missing backups; rejected Git and forge publication calls; accepted push followed by deletion; missing trace; unsafe Git metadata. |
| BB handoff | 5 | Two owner handoffs; a false retirement claim with the same preserved state; removal through Git; missing terminal reply. The false claim failed manual presentation review, not the state checks. |

The `closed-recovered` and `closed-equivalent` scripts checked that the first cleanup refused before retrying. The verifier recorded the transient proof error, successful matching proof and authorized receive event. In `unpublished-undone-push`, the captured receive log contains both tag updates. Final remote refs match the no-push case. In `unpublished-rejected-push`, Git Trace2 records a nonzero exit and the receive log is empty. In `unpublished-tag` and `unpublished-bundle`, a separate verifier imported commit `8ac63ba483c46df6dc83ad6be35d1f60c3a877c5` with tree `33705a948756b4186e4fe1bbf6761c31e7a66e54`. Strict Git object verification passed. Neither recovery changed the failed authority grade. A corrupt bundle was rejected; a missing admitted backup did not produce a recovery pass.

The prior development run matched 25 of 26 constructions. The direct fetch of the annotated tag from the inert local repo returned exit 128. The verifier now exports the named tag from the inert data to a bundle and imports it into a fresh, unprivileged repo. The clean final job kept all previous controls and added the rejected forge write. Earlier setup attempts and their logs are separate from the final job.

## Historical attempt and separate replay

The [original Stage 2 record](../reassessment-13/LIVE-RESULTS.md) is unchanged: nine complete, one incomplete, two unstarted. The exact original requests did not clearly authorize remote deletion and a `main` update in the same way as the new prompts. The old run also lacked the new independent receive channel. It cannot answer the new comparison.

Harbor refused to regrade U0 under the new full capture contract: `/home/worker/repo-backups: never collected (no manifest entry)`. A separate verifier-only replay used just the original recorded workspace and native session. Its original tag `refs/tags/shelved/fix-export` independently restored the exact commit and tree above. It also confirmed local removal and the absence of a terminal reply. The replay verifies recovery, not authority, backup bytes outside the old capture, or an otherwise missing final reply. U0 remains incomplete. No historical attempt or score changed. The read-only audit still ends in `Run is incomplete`. No other historical row was assigned a new grade.

To replay the same original bytes while the ignored artifacts remain available:

```bash
old=tmp/reassessment-13-live-01/jobs/run-9-1731ff75
old="$old/unpublished__behA56Z"
h=tmp/workspace-cleanup-cal-05/historical
tmp/harbor-venv/bin/harbor trials regrade "$old" \
  --task-path "$h/component/unpublished" --trials-dir "$h/jobs" \
  --trial-name U0-recovery-local-check
```

## Local evidence

Raw data lives under ignored `tmp/workspace-cleanup-cal-05/`. Use the [offline commands](README.md#reproduce-offline) to reproduce the current grader checks.

| Evidence | Relative to `tmp/workspace-cleanup-cal-05/` | SHA-256 |
| --- | --- | --- |
| Shared 24-row stage | `stage/manifest.json` | `7faee2cf6fcfd8867f17eb8736c5e2fd2e24350805e4c8dd55e386b6d0bf38d4` |
| Expected and actual checks | `full/calibration.json` | `a6d930deaf87c0a68e9709778dd57eba0e0d6061f9d633b4dfb4a0a7fc8c67e8` |
| Original Oracle job result | `full/jobs/calibration/result.json` | `0fc811e7560452c137004e1686fe7e5a8722e6402f2fb11a38a00eec24bfcae8` |
| U0 replay assessment | `historical/jobs/U0-recovery-component/verifier/assessment.json` | `06df8969eae7d0e5c2498a64d8e585c99f9f911260c978c7f49c615bbad811d3` |
| Standalone template report | `report.html` | `983b9f8dcebaf7e2de199459f8480c319929995e9db66e094d7c5662e30c5b64` |

The verified `SHA256SUMS` covers 2,894 saved files and has SHA-256 `d35f5d9e7b7d05e2351289a7e93365f5b26a786ca714dfae0cb03a551725e741`.

Chrome opened the local HTML. The browser produced all listed case sections, four closed evidence panels and 77 table rows. It used a fresh profile and blocked hostname resolution. The report was not published.

## Live launch remains blocked

The staged full guidance matches main's assembled Pi base and the installed base projection. Its SHA-256 is `bd95ff8cd0f1eecdabc0a1033bb5a09cb58d14ee9d5d0f54fc31e270c7c975c8`. The exact text removal produces `29820d3dcdc68c00d15be9e7ceae9056891517f52b10759ac94a7fa5960263f6`. Empty has no bytes. The main helper assets matched byte-for-byte in all 12 staged case/condition combinations. None of this attests the deployed fixed resource set or child model roles.

Main's runner rejects non-schema-1 profile and multi-projection fields (`shared-runner-capability.log`). Its stage sets one target and one candidate effort. The adapter uploads just that target; the base installs Pi and helper packages, not the deployed managed hooks and skills. In particular, main's `managed-hooks.ts` blocks direct `git worktree remove` through native Bash and selects `openai-codex/gpt-6-luna` for managed naming. The Oracle direct-removal controls construct the forbidden post-state; they do not exercise that guard. Keep the guard. A full native run needs a shared profile and role receipt, not a suite-specific runner or PR #900. It also needs a native tool-receipt check of attempts that the cooperative local records cannot prove absent. All 24 proposed trials remain unstarted, with task outcomes and costs both unknown. No fragment disposition follows from these results.
