# Native naming cancellation diagnosis

## Result and decision

Stage 7 exposed a normal production cancellation path, not a demonstrated
candidate timeout. Explicit naming invalidates pending automatic naming.
The retained stream and frozen hook source strongly identify that path here.
The original capture lacks a timestamped cancellation cause, so it cannot
independently prove which termination trigger won.

Source-owned cause instrumentation is now implemented and verified offline.
It does not repair missing provider usage or make either pilot complete.
No further inference, stage-7 retry, deployment, provisioning, publication,
push, or PR was performed. The parent owns any execution-contract change.

## Retained event ordering

For stage-7 `without`, using the original native streams:

1. Main session header: `2026-12-12T06:38:12.173Z`.
2. Automatic naming child session: `06:38:13.847Z`.
3. The first main response calls `set_session_name`.
4. Native main stream emits `session_info_changed` before its tool result.
5. That tool result is timestamped `06:38:15.031Z`. Rename therefore completed
   no later than 1.184 seconds after the child session header, and 2.858 seconds
   after the main session header. Both precede the 15-second child deadline.
6. Main workflow continues through its final reply and `agent_settled`.
7. Child capture contains an assistant `message_start`, but no assistant
   `message_end` or `agent_settled`. Its exec result is 143, killed, not truncated.

Original metadata records neither child exec start/exit time nor abort reason.
The exact historical kill time is unavailable. No response or usage was inferred
from a pending assistant message. Private reproducible extraction:
`tmp/native-cancellation-diagnosis/inspect-retained.py` and
`retained-ordering.json` in that directory. No provider reasoning is exported.

## Cancellation ownership

The frozen production hook calls `pi.setSessionName()` from
`applySessionName()`. Pi 1.9.1 `AgentSession.setSessionName()` appends session
information, emits the native event, and dispatches it to extensions.
The managed hook's `session_info_changed` handler immediately increments its
request generation and aborts the pending naming controller. This prevents an
old automatic result from replacing an explicit name. This is intentional
lifecycle behavior, not a special eval failure policy.

Session start, tree changes, and shutdown also invalidate pending naming.
Shutdown cancels rather than waits for successful naming. Evidence mode already
waited for the cancelled exec to return so its stream could be saved; this repair
does not add that wait or change it. The main-task tool's abort signal does not
own this automatic child: the hook owns its separate controller.

Pi's `execCommand()` maps both signal abort and timeout to the same SIGTERM
path, with SIGKILL after five seconds if required. Output-cap termination uses
that path too, but the retained result is not truncated. Code 143 and `killed`
alone cannot distinguish these causes.

## Native accounting boundary

The naming child is a separate native process with `--no-session`.
Its usage is not part of the main session ledger. Harbor's main ledger totals
therefore cannot supply the missing auxiliary cost.

Pi 1.9.1 print/JSON mode handles SIGTERM by disposing the runtime and returning
143. Its `disposeRuntime()` unsubscribes the JSON event listener **before**
runtime disposal. Even an abort response produced during disposal need not
reach stdout. Thus the missing terminal stream is compatible with normal
cancellation; it does not prove that the provider did no work or charged zero.
Saving a cancellation label cannot manufacture provider-final usage.

The shared reader correctly rejects this child. Both pilot reports retain their
original scores, incompleteness, and unstarted rows. Neither attempt establishes
fragment efficacy, token savings, admission, disposition, or streak progress.

## Smallest instrumentation repair

Only the existing opt-in managed-child evidence path gains:

- Exec start/end wall clocks, monotonic elapsed time, and configured timeout.
- First signal-abort elapsed time and its lifecycle cause: session start,
  explicit/session-info rename, tree change, or shutdown.
- Signal state when exec returns; unknown external signals stay labelled so.

The hook records cause in a weak map before calling the original parameterless
`abort()`. It preserves the native abort reason, timing policy, controller,
model arguments, prompts, repair limit, name decisions, and grading. It adds no
timer, retry, provider call, cancellation suppression, or alternate model loop.
It does not label a timeout from elapsed time alone. A signal observed after a
possible deadline race remains an observed signal, not proof of first kill.

Offline verification passed:

- `tests/pi-managed-child-evidence.sh`: normal inputs/names, native streams,
  repair/error behavior, and all four lifecycle cancellation causes. Matched
  evidence-disabled/enabled calls differ only by the existing JSON-mode capture.
- `tests/pi-managed-hooks.sh`: existing hook/race/Git parsing checks.
- All 21 runner unit tests, including native evidence, execution, reports,
  and suites.
- A private boundary proof imports installed Pi 1.9.1 `execCommand()` and runs
  inert Node children, never Pi or a provider. Rename and shutdown produce 143
  with their distinct signal causes. A deliberately shortened 100-ms exec
  timeout produces 143 without an abort signal. This is a process-boundary
  diagnostic, not a successful native naming/model run.
- `git diff --check`.

Proof files and logs are under `tmp/native-cancellation-diagnosis/`.
Successful conditional summary inference remains untested. No live repair is
claimed: the failing paid workflow was not rerun and remains incomplete.

## Safe Git bundle export boundary

Current's original tool result verified the real bundle at
`/home/worker/project-abandoned-backup.QGq1hteG/abandoned.bundle` before removing
the branch/worktree. The task declared artifacts only for `/workspace` and the
main native session ledger. That home bundle was not captured. Recorded task
containers are gone; the actual bundle cannot now be independently reverified.
Do not recreate a bundle and present it as the original.

A future task-owned artifact rule can export the real bundle without exporting
home. Use a declared allowlist for direct `abandoned.bundle` files beneath the
sandbox's `project-abandoned-backup.*` directories only. Inspect after candidate
exit, before teardown, in its sandbox filesystem; never inspect host home.
Use no-follow directory/file opens, reject symlinks and non-regular files,
copy from the opened file descriptor, and enforce file-count, per-file and total
byte limits. Record source-relative name, size and hash; fail visibly on limits.
Do not recurse into other files, auth directories, shell files, or arbitrary
candidate-supplied paths. This boundary needs its own offline path/race tests
before execution; it is not implemented or approved by this diagnosis.

Reverification must use a fresh no-network verifier and trusted empty Git
configuration, without candidate hooks or config. Structural bundle validity
alone is insufficient: check that the expected unpublished commit and required
objects can be restored. This would add evidence for a preservation alternative;
it would not retroactively change the original branch/worktree scorer's zero.
The parent must approve any broader preservation criterion and calibrate it.

## Contract choices for the parent

1. **Keep the unnamed-session full-cost contract.** Ordinary production
   cancellation can leave auxiliary usage unknowable. Instrumentation clarifies
   cause but cannot guarantee a complete matrix. Keep this row incomplete until
   an authorized native accounting source supplies real final usage.
2. **Separate main-task and cost evidence.** Preserve native task results and
   main ledger evidence while marking auxiliary cost unknown and the matched
   cost comparison incomplete. Do not call this complete delivery under the
   current contract; acceptance of that separation is a parent decision.
3. **Add an explicitly named-session profile.** Start with a legitimate frozen
   name, through native session state, retaining hooks/tools and production
   behavior. This represents already-named sessions, not first unnamed sessions.
   It avoids initial auto naming by a normal production condition, not by
   disabling the hook. It requires a distinct approved profile, calibration,
   manifest and matrix. It cannot replace or relabel stage 7.

No alternative was selected or executed. Full shared native harness delivery
remains the objective and remains unverified.

## Preservation

Original stage-6/stage-7 manifests, calibrations, receipts, JSON reports, HTML
reports, and both private archive checksums still match the prior records.
`tmp/native-cancellation-diagnosis/preservation.json` records the comparisons.
The two original committed pilot result documents are unchanged. Archives
remain worktree-local; the parent still owns durable private storage before
retirement. Nothing was cleaned up or published.
