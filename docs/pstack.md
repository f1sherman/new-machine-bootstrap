# pstack

[pstack](https://github.com/cursor/plugins/tree/main/pstack) is poteto's set of
engineering workflows. The managed setup provides explicit `poteto-mode`,
`pstack`, and `setup-pstack` entries. It stays installed and maintained like other tooling.
It does not replace Superpowers or change the default delivery workflow.

## Use it

Start a fresh Claude Code or Codex session after provisioning. The pstack entry
points are no longer installed for Pi. Pi still gets the standalone `deslop`
and `control-cli` skills; neither needs delegation.

| Harness | Direct workflow | Skill router |
| --- | --- | --- |
| Claude Code | `/poteto-mode <task>` | `/pstack <skill> <task>` |
| Codex | `$poteto-mode <task>` | `$pstack <skill> <task>` |

Use `poteto-mode` to pass the whole task to the upstream workflow. Use `pstack`
to select a leaf skill by its exact upstream directory name. Without a matching
name, it selects poteto-mode. Both entries open help without arguments. The
local adapter maps upstream instructions to the current harness. Individual
leaf skills are not registered as separate commands.

## Model setup on each machine

Run `/setup-pstack` or `/pstack setup-pstack` in Claude Code. Repeat setup on
each machine. Codex uses its native tools without a saved role profile.

Setup discovers the choices exposed by the current session's delegation tools,
asks for a budget, recommends a model for every pstack role, and asks you to
confirm the complete table. It uses current capabilities rather than a fixed
model list. Recommendations are not a benchmark or a guarantee of the best
model. A catalog entry does not prove subscription entitlement; an actual
service denial needs a new choice, not a silent fallback.

The budgets are unlimited (max), large (xhigh), medium (high), and small (medium).
These are targets: setup uses only reasoning controls the current model and
harness actually support. The budget guides model choice without setting per-delegate reasoning in Claude Code. Inheritance aliases retain the parent model and omit effort
overrides; native agent reasoning defaults can still apply.

Confirmed choices are stored in `~/.local/state/pstack/models/claude-code.json`.
This private file is not provisioned or synchronized. A copied-host profile is
rejected. Run setup again to change choices. The new profile applies to the next
task without a restart.

## Native agents and models

Selection precedence is an explicit user choice, a saved role choice, then
inheritance for an unconfigured or omitted role. The adapter validates saved
choices against the current session's catalog before spawning. A missing model
or unsupported saved reasoning level blocks the affected role and asks for
setup. It never silently selects a different model. The parent chat model does
not change. Separate contexts on one model are not multi-model consensus. An
explicit request for model diversity still requires distinct available models.

`how` uses one read-only explainer for a narrow question. Larger questions use
explorers followed by an explainer. Claude Code and Codex use their
current native delegation interfaces. Existing session authorization and
orchestration rules apply. Delegates execute assigned roles directly rather
than recursively re-running the router.

The saved role map and adapter take precedence over repeated upstream model defaults.
It also preserves repository, test-value, verification, provisioning, secrets,
and publication policies. Existing PR workflows remain in charge.

Cursor-only services are not installed. Missing optional integrations must be
reported; an essential missing capability blocks the affected step rather than
being treated as passed. The scripts in the snapshot are not installation hooks.
Inspect them and their dependencies before any authorized execution.

## Installation layout

- Entries: `roles/common/files/config/skills/pstack/{pstack,poteto-mode,setup-pstack}/`.
- Shared adapter: `roles/common/files/config/skills/pstack/pstack/ADAPTER.md`.
- Official source: `roles/common/files/vendor/pstack/`.
- Deployed reference: `~/.local/share/new-machine-bootstrap/pstack`.
- Selected dependencies: `roles/common/files/vendor/pstack/external/{deslop,control-cli}/`.
- Dependency license: `roles/common/files/vendor/pstack/external/LICENSE`.
- Deployed dependencies: `~/.local/share/new-machine-bootstrap/skills/pstack-dependencies/{deslop,control-cli}/`.
- Entry links: `pstack`, `poteto-mode`, and `setup-pstack` under `~/.pi/agent/skills/`,
  `~/.claude/skills/`, and `~/.codex/skills/`. Each also has `deslop` and
  `control-cli` links.

The three local entries and both selected dependencies are discoverable.
The pstack runtime skills, support files, agent briefs, documentation, and MIT
license remain outside skill discovery. Selected upstream-only tests and fixtures
are omitted. The updater records source
provenance, SHA256 checksums, and modes for both packages. It does not install
the rest of `cursor-team-kit` or any Cursor services.

After provisioning, reload native Pi or start a fresh session so its catalog
includes `deslop` and `control-cli`. BB sessions can need an agent-session restart
to refresh the catalog. Installing the skill does not resume a previously blocked task.

```bash
bin/provision --tags managed-skills
```

## Automatic updates

`tool_versions.git_commits.pstack` in `vars/tool_versions.yml` pins the official
`cursor/plugins` main branch by SHA. The selected `cursor-team-kit` dependency
uses the same SHA and is regenerated with pstack. Upstream does not publish
tags or releases.
Renovate checks that branch's digest through its `git-refs` datasource in the
existing hourly workflow. Its pstack rule regenerates the snapshot and proposes
a dependency PR containing both the new pin and the complete generated diff.

The command allowlist permits exactly `bin/update-pstack` for this dependency.
Generated changes are limited to the version file and pstack vendor tree. The
datasource has no release timestamps, so this dependency explicitly uses no
minimum release age. Normal review and merge requirements still apply; this
configuration does not enable automatic merging. Accepted updates reach machines
through normal provisioning, not by an unreviewed background pull.

To regenerate or check the pin manually:

```bash
bin/update-pstack
bin/update-pstack --check
```

With Git 2.54 or later, the updater retries the initial HTTP request once if
GitHub returns HTTP 429. Git waits for the server's `Retry-After` delay, or
waits 60 seconds if the delay is zero or absent. If the server asks for more
than 120 seconds, the update fails without a retry. Older Git versions do not
retry.

The updater fetches the exact SHA, selects runtime paths, rejects symlinks and
unsupported entries, preserves executable modes, and replaces the generated
snapshot. Under each selected skill's `scripts/` directory, it omits directories
named `test`, `tests`, or `__tests__`, plus files matching `*.test.*`, `*.spec.*`,
`*.test-helper.*`, or `*.compile.ts`. These case-sensitive rules apply to pstack
and the selected dependencies. New matching tests are omitted on every update.
Other fixtures, assets, and files outside script directories remain selected.
Unusually named tests still need review. Git export attributes cannot omit or
rewrite selected files.

The pinned statechart runtime writes only to a new or empty output folder and
publishes output by rename. NMB's tests in `tests/pstack-statechart-safety.test.mjs`
check that nested user files and symlink targets remain untouched. The updater
retains `patches/pstack-statechart-safety.patch` only for older pins with the
`statechart.mjs` entry point. Its source checksum blocks unreviewed changes to
that older runtime; the current TypeScript runtime needs no local patch.
A lock serializes updater runs. A failed replacement restores
the previous snapshot. If restoration fails or the process is killed, the backup
stays beside the vendor tree and subsequent runs stop for recovery instead of
deleting it. Removed upstream files cannot linger. Check
mode detects extra, missing, modified, or executable-mode-changed files without
changing the snapshot. Local portability policy belongs in the adapter, not in
hand edits to generated upstream files.

## Feedback

A separate one-shot continuation asks Brian about usefulness after one week.
That feedback does not expire or disable the installation. Any later removal
is a separate user decision. Scheduling and feedback state do not belong in the
installed skills.
