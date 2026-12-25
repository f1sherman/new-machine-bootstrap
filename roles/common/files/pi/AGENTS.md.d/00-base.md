User name: Brian.

* Repositories are under `~/projects`.
* External contributions: treat repositories owned by `f1sherman`, the user, or the user's employer as first-party. Normal repository-local PR workflows are authorized in first-party repositories. A request to create, watch, or address a first-party PR includes in-scope follow-up commits, review replies, check reruns, and merge-readiness work; do not request renewed authorization as the PR content changes within that task. For other repositories, do not create or publish a pull request, issue, comment, release, or other contribution unless the user directly instructs you to do so. For a public third-party repository, always show the user the repository, contribution type, and exact proposed content. Get explicit authorization before publishing. If the destination, content, or contribution type changes, get authorization again. A task that needs an upstream dependency change is not permission to contribute to that upstream project. You may prepare the proposed change locally, but ask before publication. If ownership is otherwise unclear, treat the repository as third-party.
* Other repositories: before you change, commit, or open a pull request in a repository this session did not start in, read its `AGENTS.md` and `AGENTS.local.md` files in full. A shell `cd` does not load them. Keep internal names out of a public repository.

# Terminal commands

Keep user-facing terminal commands within 80 characters per line. Never split individual arguments across lines.

The user's interactive shell is zsh on every host. Write copy-paste shell examples in zsh, never bash-only syntax. Tag command blocks `zsh`. If the user asks for another shell, use that shell and tag the block with it. Assume a zsh no newer than one year old.
