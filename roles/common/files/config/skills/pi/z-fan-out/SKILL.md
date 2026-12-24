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
2. The harness is Pi. The tool list has `watch_pr` and `create_pull_request`.
3. The repository is a git repository with a GitHub remote.

Do not run this skill in any other harness. Do not fall back to shell-launched
agents or Pi subagents.

## 1. Plan the split

1. Read the request and inspect the code. Get the big picture first.
2. List the pieces. Each piece must:
   - produce one PR;
   - touch files that no other piece touches, or touch them in a clearly
     ordered way;
   - have a check that proves it is done.
3. Mark dependencies. A piece that needs another piece's code is a stacked
   piece. Start it after its base piece has a branch. Base it on that branch.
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
- `--base-branch <main branch, or the base piece's branch for a stacked piece>`
- `--title "<short piece name>"`
- `--prompt-file -` with a quoted heredoc

Do not set `--provider` or `--model` unless the user asked. The child uses the
project defaults.

Each child prompt must be self-contained. Include:

- the overall goal, in two sentences;
- this piece's scope, and what other pieces own (so the child stays out);
- the branch name and base branch;
- the done condition and how to verify it;
- the rule: follow repository instructions; open a PR when verified; reply
  with the PR URL;
- the rule: if blocked, or if the plan looks wrong, stop and say so in the
  final message. Do not guess across piece boundaries;
- the rule: when the PR opens, send the orchestrator its URL at once. Then call
  `watch_pr` on it. Fix failing checks, unresolved review threads, and merge
  conflicts yourself;
- the rule: if the same check still fails after two fix attempts, stop and
  tell the orchestrator. Also tell it when you are otherwise stuck, and when
  the PR is green, has no unresolved threads, and has no conflicts. Send no
  other status messages;
- the rule: expect messages from the orchestrator thread, and follow them.

Record each child: thread ID, piece, branch, base, PR URL (when known), state.
Keep this table in the thread. Update it after every event.

## 3. Orchestrate

Do not block on one child. Use `bb thread list`, `bb thread show <id>`, and
`bb thread wait <id> --timeout <short>` to check state. Use the wake-ups bb
sends when a child finishes a turn.

Each child watches its own PR. The child's prompt (section 2) tells it to call
`watch_pr` on its PR and to fix failing checks, unresolved review feedback, and
merge conflicts itself. Do not call `watch_pr` here. Do not relay PR events.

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

A PR is ready when all are true: checks pass, no unresolved review threads,
no conflicts, and the child confirms it is done. Verify with `gh pr view`,
`gh pr checks`, and a GraphQL query for
`reviewThreads(first: 100, after: $cursor) { pageInfo { hasNextPage endCursor }
nodes { isResolved } }`. Repeat with `after` until `hasNextPage` is false, so
no page is missed. `gh pr view` and `gh pr checks` do not show thread
resolution. Do not trust a child's claim alone.

Tell the user, in this thread:

- which PRs are ready;
- the merge order, with the reason (base before stacked, shared-file order);
- what must be retargeted or rebased after each merge.

Do not merge. Only the user merges, unless the user says otherwise. After a
merge, check the remaining PRs for new conflicts and tell their children.

## 6. Finish

Stop when all PRs are merged or the user ends the work. Then:

1. Give a short summary: pieces, PRs, outcome.
2. Tell any child with a live monitor to stop it with `watch_pr_stop`.
3. Archive or clean up children only if the user asks.
