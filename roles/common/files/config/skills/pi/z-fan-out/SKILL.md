---
name: z-fan-out
description: Use only in a BB Pi session when the user wants to split a change into parallel pieces, run each piece in a child thread, and have this thread orchestrate the child threads and their PRs until they are ready to merge.
---

# Fan out

Split one change into independent pieces. Run each piece in a BB child thread.
This thread becomes the orchestrator. It does not implement the pieces.

## Preconditions

Run these checks first. Stop and tell the user if any check fails.

1. `BB_THREAD_ID` is set, and `bb status` shows a current thread.
2. The harness is Pi and BB can spawn isolated Pi child threads.
3. In the Git worktree, read the repository instructions and detect the PR
   provider from `origin` with the repository's PR workflow.
4. Confirm the workflow can open PRs, monitor them, verify readiness (section 5)
   and stop monitoring for that provider. Name any missing capability before
   spawning children. Keep private hosts, URLs and credentials out of public output.

Do not run this skill in any other harness. Do not fall back to shell-launched
agents or Pi subagents.

## 1. Plan the split

1. Read the request and inspect the code. Get the big picture first.
2. List the pieces. Each piece must:
   - produce one PR;
   - touch files that no other piece touches, or touch them in a clearly
     ordered way;
   - have a check that proves it is done.
3. Mark dependencies. Stack a dependent piece only if PR creation and
   monitoring both support stacks. For a stack, wait for the base piece's
   branch. Otherwise wait for its PR to merge and use the main branch.
4. Size each piece for human review: about 200 lines of non-test,
   non-documentation change. Split a larger piece further. Tests and docs
   for a piece go in that piece's PR and do not count toward the 200 lines.
   If a change is already that small, say so and propose one thread instead.
5. Show the user the plan: pieces, branch names, dependencies, merge order.
   Start the children only after the user agrees, unless the request already
   said to go ahead.

## 2. Start the children

For each piece, run `bb thread spawn` with these options:

- `--parent-self`
- `--new-environment worktree`
- `--base-branch <base piece's branch for a stack; main branch otherwise>`
- `--title "<short piece name>"`
- `--prompt-file -` with a quoted heredoc

Do not set `--provider` or `--model` unless the user asked. Confirm the
selected settings run Pi before spawning.

Each child prompt must be self-contained. Include:

- the overall goal, in two sentences;
- this piece's scope, and what other pieces own (so the child stays out);
- the branch name and base branch;
- the done condition and how to verify it;
- the detected provider and repository workflow. Follow repository instructions
  and publication gates. After verification, open the PR through that workflow
  (e.g. `z-pull-request`). Never merge or enable auto-merge;
- the rule: if blocked, or if the plan looks wrong, stop and say so in the
  final message. Do not guess across piece boundaries;
- the rule: send the orchestrator the PR URL as soon as it opens. Verify the
  workflow's monitor is active for this PR and branch. If needed, start it
  through the repository's monitoring workflow (e.g. `z-monitor-pr` in BB).
  Keep its ID for cleanup. Report missing monitoring as a blocker. Fix failing
  checks, unresolved review feedback and conflicts within scope;
- the rule: if the same check still fails after two fix attempts, stop and
  tell the orchestrator. Report other blockers immediately. Confirm readiness
  only after verifying the provider checks in section 5 (include them in the
  prompt). After merge, stop any live monitor through the same workflow, verify shutdown
  and report the outcome and any unpublished work. Send no other updates;
- the rule: expect messages from the orchestrator thread, and follow them.

Record each child: thread ID, piece, branch, base, PR URL (when known), state.
Keep this table in the thread. Update it after every event.

## 3. Orchestrate

Do not block on one child. Use `bb thread list`, `bb thread show <id>`, and
`bb thread wait <id> --timeout <short>` to check state. Use the wake-ups bb
sends when a child finishes a turn.

Each child owns its PR monitor and fixes. Do not start a second monitor or
relay PR events.

When a child reports its PR:

1. Record the URL.
2. Check the diff against the piece scope. If it strays, tell the child.

Step in only when:

- a child reports it is stuck, or the same check fails after two fix
  attempts: surface it to the user (section 4);
- a base piece changes in a way that affects a stacked piece: tell the stacked
  child to rebase and what changed;
- a child is idle with no PR: ask for status once.

Do not ask a child for status while its PR waits on CI. A status reply wakes
this thread and invites another request. Send the child one message per issue
with `bb thread tell <id>`. Use `--message-file -` for long text. Do not send
thanks or acknowledgements.

Keep the big picture. After any event, ask: does this change another piece?
Examples: an interface renamed, a design decision reversed, a base PR
rewritten, a scope moved between pieces. If yes, send each affected child a
message that states what changed and what to change in its approach or PR.
If the plan itself is wrong, tell the user and propose a new split before
you redirect children.

## 4. Surface blockers

Tell the user in this thread, at once, when:

- a child needs a decision, access, or an answer only the user can give;
- a child fails or stops with an error you cannot resolve by message;
- children disagree, or a requirement conflicts across pieces;
- a check keeps failing after two fix attempts.

State the blocker first, then the options, then your recommendation. Link the
child with `@thread:<id>`. Do not interrupt the user for routine progress.

## 5. Report merge readiness

Require the child's confirmation and independently verify the open, non-draft
PR against its expected base and current head. Use fresh provider evidence:
checks pass, required approvals are present, no review feedback remains
unresolved and there are no conflicts. Read all pages of results.

Use the repository's provider helpers or authenticated API for PR state,
head commit statuses, reviews and comment threads. Verify each thread's
resolution directly. A PR summary or comment count is not enough.

If the head changes, repeat verification. Report missing or inconclusive
evidence as a blocker, never as ready.

Tell the user, in this thread:

- which PRs are ready;
- the merge order, with the reason (base before stacked, shared-file order);
- what must be retargeted or rebased after each merge.

Leave merges to the user. After a merge, check the remaining PRs for new
conflicts and tell their children.

## 6. Archive each finished child

As each PR merges, verify the merge with the provider and record the child's
final outcome. Do not wait for other PRs. A ready or idle child with an open
PR still owns its monitor.

1. Confirm the child reported monitor shutdown. Keep worktrees intact for
   the safety checks below.
2. BB also archives descendants and can remove worktrees. Verify the recorded
   child is idle, has no unarchived descendants or cleanup holds, and has a
   clean, fully published worktree. Check that no other unarchived thread
   uses that worktree. If any check fails or is uncertain, leave the child
   unarchived and report the blocker.
3. Automatically run `bb thread archive <id> --json` for that child. Verify
   `bb thread show <id> --json` returns the same `.thread.id` and a non-null
   `.thread.archivedAt`. Record the result or report the failure.
4. After verified archival, leave managed worktree retirement to BB. Follow
   repository rules for any remaining cleanup.

When all PRs merge or the user ends the work, summarize the pieces, PRs and
outcomes. On early cancellation, tell all unfinished children to stop work,
publication and monitoring. Confirm shutdown or report any blocker. Leave
unfinished children unarchived.
