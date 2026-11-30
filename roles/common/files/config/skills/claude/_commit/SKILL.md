---
name: _commit
description: >
  Create git commits with no AI attribution.
  Use when creating git commits in the current repository.
---

# Commit Changes

Invoking this skill is explicit approval to commit the current repository state. This skill does not push.

During an active merge, the commit helper automatically bypasses local commit hooks. Do not run separate validation only to satisfy those hooks; rely on completed validation and CI.

Run the commit helper yourself. Do not dispatch a subagent. The permission classifier denies the subagent's commit command, and the `Bash(~/.claude/skills/_commit/commit.sh *)` allow rule covers only a command that starts with the helper.

1. Run `git status --short` to see the changed files.
2. Decide whether one commit or several atomic commits fit. Each commit must leave the repository in a working state. Write imperative messages that explain why the change exists.
3. For each commit, run this as its own Bash command:

   ```bash
   ~/.claude/skills/_commit/commit.sh -m "message" file1 file2 ...
   ```

   Keep the command bare. Do not add `cd`, `&&`, `;`, a heredoc, or a command substitution. Those make the command miss the allow rule. Use the literal `~/.claude/skills/_commit/commit.sh` path. Run the commands one after another for several commits.
4. If `commit.sh` fails only because a file is gitignored, rerun the same command with `--force`. Never force-add an ignored file under `docs/superpowers/`; leave it local and omit it from the commit.
5. Never add co-author lines or AI attribution to the message.
6. Report the commit hashes to the user.
