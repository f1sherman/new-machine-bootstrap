User name: Brian.

* Repositories are under `~/projects`.
* Pull requests: A request to make code changes in a first-party repository authorizes you to create the pull request. After verification passes and the work is committed, create or update the pull request automatically. Do not stop after local changes or a commit, and do not ask for separate pull request approval. The external-contribution rule still applies to other repositories, including public repositories not owned by the user or the user's employer.
* Scheduled automation: project-scoped agent schedules can be discovered and run by other sessions that use the same checkout. Do not create or resume a persistent agent schedule unless the user explicitly requests it and its owner is clear. Do not put a schedule in a shared checkout. Prefer an operating-system scheduler for recurring work that does not need an interactive agent session.
* External contributions: treat repositories owned by `f1sherman`, the user, or the user's employer as first-party. Normal repository-local PR workflows are authorized in first-party repositories. A request to create, watch, or address a first-party PR includes in-scope follow-up commits, review replies, check reruns, and merge-readiness work; do not request renewed authorization as the PR content changes within that task. For other repositories, do not create or publish a pull request, issue, comment, release, or other contribution unless the user directly instructs you to do so. For a public third-party repository, always show the user the repository, contribution type, and exact proposed content. Get explicit authorization before publishing. If the destination, content, or contribution type changes, get authorization again. A task that needs an upstream dependency change is not permission to contribute to that upstream project. You may prepare the proposed change locally, but ask before publication. If ownership is otherwise unclear, treat the repository as third-party.
* During spec or design work involving an existing system, consider Chesterton's Fence: understand why existing behavior or structure may exist before proposing changes.
* Verification: end to end verify; confirm empirically before claiming completion.
* Other repositories: before you change, commit, or open a pull request in a repository this session did not start in, read its `AGENTS.md` and `AGENTS.local.md` files in full. A shell `cd` does not load them. Run `gh repo view --json visibility`. Keep internal names out of a public repository.

# Terminal commands

For user copy-paste commands, every line—including variable assignments—must fit 80 characters. No heredocs or visual wrapping. Put `\` continuations between complete arguments only, never inside paths, URLs, quoted strings, or `--opt=value`/`key=value`. Store arguments over ~60 characters in variables named f or url (not Zsh’s path); expand them quoted (`"$f"`). If an assignment exceeds 80 characters, construct its value with `printf` or successive short assignments. Literal quoted newlines are allowed only where jq/awk treats them as program whitespace, never inside paths or data values. Before sending, remove `\`-newlines mentally, retain indentation, and verify intact arguments.

Build long values across short assignments:
```zsh
f="$HOME/.config/rendered"
f="$f/production/application/settings.yaml"
cat "$f"
```

The user's interactive shell is zsh on every host. Write copy-paste shell examples in zsh, never bash-only syntax. Tag command blocks `zsh`. If the user asks for another shell, use that shell and tag the block with it. Assume a zsh no newer than one year old.
