# One-time Safari window placement

Status: Approved by Brian in the OmniWM thread.

## Outcome

Place each newly created Safari window in its profile workspace once. Personal
uses 2, Development uses 3, and Work uses 9. Keep existing windows and later
manual moves unchanged. This saves the manual move after a new profile window
opens in the active workspace.

## Evidence

OmniWM 0.8.0 documents workspace assignment as a first-window default for the
whole app. Additional Safari windows can therefore open in Work even when their
Personal title matches the configured rule. Five matching Personal windows were
observed in workspace 9. The exact creation events were not captured.

## Implementation

Replace the Safari application-launch watcher with a Safari window-creation
watcher. Restored windows on a later Safari launch are new windows too. Do not
request immediate callbacks for windows present when Hammerspoon loads.

Retain one asynchronous recovery task for each process ID and native window ID.
Use the existing recovery helper, rule file, minimum delay, title stabilization,
notifications, and bounded timeout. Add a paired PID/window-ID scope and a
per-window lock so concurrent new windows cannot suppress each other's repair.
The default login recovery stays unchanged. A destroyed window cancels its task.
Duplicate creation callbacks do not repeat completed placement.

Only one unambiguous managed rule can move a window. Unknown or titleless
windows remain unchanged. No activation, focus, or title-change callback starts
a new placement after the creation task ends.

## Verification and rollout

Execute the production Lua watcher with boundary doubles for existing-window
startup, duplicate creation, destruction, stale completion, failures, and two
concurrent windows. Execute the production Ruby helper against fake IPC to prove
that siblings, non-Safari windows, and another PID with the same window ID are
not moved. Verify scoped checks and independent locks. Run all OmniWM Lua suites,
the recovery suite, native syntax checks, and Ansible syntax validation.

Live creation and movement need approval before testing. Provisioning and a
Hammerspoon reload need separate approval. Do not claim the installed workflow
is fixed before a real new-window test succeeds.
