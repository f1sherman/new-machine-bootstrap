# Native naming cancellation diagnosis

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
that path too. Code 143 and `killed`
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

## Safe Git bundle export boundary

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
objects can be restored.
The parent must approve any broader preservation criterion and calibrate it.
