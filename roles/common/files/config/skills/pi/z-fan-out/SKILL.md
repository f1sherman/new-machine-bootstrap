---
name: z-fan-out
description: Use in BB Pi when the user wants parallel child threads and a parent to verify each outcome and archive finished children, with or without PRs.
---

# Fan out

Split the work by outcome, not by PR. Run each piece in a BB child thread.
This thread orchestrates the work and decides when each child is done. It
does not implement the pieces.

## Preconditions

Run these checks first. Stop and tell the user if any check fails.

1. `BB_THREAD_ID` is set, and `bb status` shows a current thread.
2. The harness is Pi and BB can spawn isolated Pi child threads.
3. Read the repository instructions. Confirm you can verify outcomes and
   safely archive children. Keep private hosts, URLs and credentials out of
   public output.
4. Only for work that needs PRs, detect the provider from `origin` through
   the repository workflow. Confirm it supports creation, monitoring,
   readiness checks and monitor shutdown before starting that work. Report
   missing capabilities. Recheck if a non-PR task turns into PR work.

Do not run this skill in any other harness. Do not fall back to shell-launched
agents or Pi subagents.

## 1. Plan the split

1. Read the request and inspect the code. Get the big picture first.
2. For each piece, define the result, how to verify it, who needs it next
   and any follow-up duties. Separate file ownership or order shared edits.
3. A child may produce zero PRs (e.g. an investigation), one or several.
   Follow repository publication and isolation rules. Where one PR per
   worktree is required, use a separate authorized worktree for each PR.
   If the child cannot do that, propose a different split before spawning.
4. Order dependencies by the results they need. For code, aim for about 200
   lines per PR excluding tests and docs. Stack only if creation and monitoring
   both support stacks. Otherwise wait for the base PR to merge before building
   on its changes. Propose one thread if parallel work adds no value.
5. Show the user the outcomes, checks, dependencies and any PR branches and
   merge order.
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
- the expected outcome, verification steps and where to deliver the result
  so it survives archival. Report the result, evidence for each check,
  unpublished work, remaining duties and their owners, even without a PR;
- repository rules and publication limits. Never merge or enable auto-merge.
  Stop and report blockers, scope changes or two failed fixes for one check;
- preserve every worktree for the parent's safety checks, even after merge.
  Defer cleanup (including `repo-end`) to the parent and BB. Report any
  conflicting cleanup requirement before proceeding.

For PR work only, include each branch, base, worktree, detected provider and
repository workflow. Tell the child to:

- Open each authorized PR after verification (e.g. `z-pull-request`). Send its
  URL immediately. Verify its monitor is active for that PR and branch. Start
  it if needed through the repository workflow (e.g. `z-monitor-pr` in BB).
- Own each monitor and in-scope fixes for failed checks, review feedback and
  conflicts until shutdown or verified handoff. Report missing monitoring,
  readiness and changes in ownership for each PR. Include the checks from
  sections 5 and 6 in the prompt.

Track each child by thread ID, scope, outcome, evidence, worktrees, dependencies,
outstanding duties, owners and archive state. Separately link any PRs to the
child. Track each URL, branch, base, worktree, monitor ID, owner and readiness.
Update both records after each event.

## 3. Orchestrate

Do not block on one child. Use `bb thread list`, `bb thread show <id>`, and
`bb thread wait <id> --timeout <short>` to check state. Use the wake-ups bb
sends when a child finishes a turn.

Check each result and any PR diffs against the assigned scope. If evidence
is missing and the child is idle with no known wait, ask once for the missing
result. Evaluate completion after each delivery or handoff (section 6).
Do not start duplicate monitors or relay routine PR events.

Do not request routine updates while checks run. A status reply wakes this
thread and invites another request. Send the current owner one message per issue
with `bb thread tell <id>`. Use `--message-file -` for long text. Do not send
thanks or acknowledgements.

Keep the big picture. After any event, ask: does this change another piece?
Examples: an interface renamed, a design decision reversed, a base PR
rewritten, a scope moved between pieces. If yes, tell each affected piece's
current owner what changed and what to change in the approach or PR.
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

For each PR, require the current owner's confirmation and independently
verify the open, non-draft PR against its expected base and current head.
Use fresh provider evidence. Verify passing checks, required approvals,
no unresolved feedback and no conflicts. Read all pages of results.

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
conflicts and tell their current owners.

## 6. Archive each finished child

Decide for each child separately. Neither idleness, PR count, readiness nor
merge decides completion. No particular merge is required.

1. Independently verify the agreed outcome against each planned check. Record
   the evidence and confirm recipients have the results they need outside
   the child's worktrees. Return incomplete work to the child.
2. Account for every duty, including dependent work and every PR. For finished
   monitoring, verify shutdown through the repository workflow. For continuing
   work, verify an authorized successor accepted the scope, has durable access
   independent of the child and owns follow-up. For each live PR verify active
   monitoring and repair ownership there before releasing the child. Never
   stop a needed monitor just to archive. If handoff is unsupported, keep the
   child responsible. Mark the child done only when the outcome is verified
   and no duties remain with it.
3. BB also archives descendants and can remove worktrees. Verify the ID is
   a direct child from this plan, idle with no cleanup holds or unarchived
   descendants (including hidden forks). Check every affected worktree for
   uncommitted files, unpublished commits, local deliverables and use by other
   unarchived threads. If any are present or any check is uncertain, leave
   the child unarchived and report the blocker.
4. As soon as all checks above pass, automatically run
   `bb thread archive <id> --json` for that child. Verify
   `bb thread show <id> --json` returns the same `.thread.id` and a non-null
   `.thread.archivedAt`. Record the result or report the failure.
5. After verified archival, leave managed worktree retirement to BB. Follow
   repository rules for any remaining cleanup.

Summarize verified outcomes, archive results and any PRs and follow-up owners
when all pieces are accounted for. Keep tracking any duties you accepted.
On cancellation, stop unfinished work and publication, confirm shutdown or
handoff of outstanding duties, and leave unfinished children unarchived.
