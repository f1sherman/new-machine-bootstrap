# Shared native guidance evaluation design

## Goal and recommendation

Give Brian one repeatable way to retest migrated guidance after a model or
workflow change. Select every case linked to one stable guidance ID without
rebuilding a fragment-specific experiment.

Extend `evals.runner`, not the agent loop. Add a guidance registry, case links,
a reproducible installation profile, and a suite planner. Keep Harbor, native
Pi, the enforced network boundary, separate verification, and frozen evidence.
Add a shared HTML renderer from the existing report template. Publication stays
outside the candidate and under the parent session's authority.

The expected benefit is less repeated setup and less manual work to find cases.
The registry also prevents an old excerpt study from being reported as a test
of today's full instruction stack.

This is a design proposal. It does not approve implementation, inference,
guidance changes, publication, deployment, or a disposition.

## Scope and design review

- Base is merged PR #877, commit
  `b265eadf68ceb80da2169660f5aa2d9f83ec47a5`.
- Work uses the dedicated BB design checkout. No other child was started.
- The design owner reviewed this document against the requirements and actual
  source boundaries. This was self-review, not an independent panel review.
- The parent owns acceptance, production inspection, run approval, publication,
  user communication, and any later shipping decision.
- No production guidance, runner, package, or deployment file changed here.
- No provider inference, Docker build, deployment, publication, push, PR, merge,
  or cleanup ran. Offline staging is not a completed guidance evaluation.
- The exact document path is
  `docs/superpowers/shared-native-guidance-eval-harness-design.md`.
  `git check-ignore -q` does not ignore that path. Commit the design locally as
  repository policy requires. Do not open a plan-only PR.

Task guidance was the installed pstack adapter and upstream poteto-mode.
Repository policy and the explicit design-only boundary take precedence.
The native harness is Pi. The required read-only model-profile lookup succeeded.
No role dispatch or model selection was needed. The no-comments delegate and
upstream eval arena were not run because this task forbids other children and
inference. Local document review is not a substitute claim of panel consensus.

The Laziness Protocol principle changed the architecture choice. Reuse the
existing execution and evidence path instead of creating another controller.
Technical-writing and unslop guidance changed the document structure and prose.

## What exists at the base

These findings come from repository source, not inspection of deployed state.

| Source | Supported behavior and consequence |
| --- | --- |
| `evals/runner/run.py` | `stage()` freezes guidance, tasks, template, assets, assembler, and runner. Schema 1 studies select one fragment file and one target. It rotates `current`, `without`, and `empty`. There is no stable guidance registry or cross-package case query. |
| `bin/assemble-guidance` | Sorts fragment filenames and preserves the `.space.md` and `.blank.md` separators. The runner proves that removing one fragment reconstructs the alternate bytes exactly. Keep this assembler. |
| `roles/common/tasks/main.yml` | Checks the generated Pi base, deploys `00-base.md`, and runs `pi-agent-assemble-agents`. It also deploys loose extensions, settings, managed skill trees, and the pinned pstack reference. A base-only study does not install this complete resource set. |
| `roles/common/files/bin/pi-agent-assemble-agents` | Concatenates deployed `AGENTS.md.d` files with a newline after each. This is a second assembly step after the base-fragment compiler. Do not omit it when matching deployed global bytes. |
| `roles/common/files/bin/link-managed-skill-tree` | Creates links to canonical skill trees. Pi receives Pi-specific skills, the explicit shared eval-design skill, AI Hero skills, pstack entries, and selected pstack dependencies. The entire common tree is not linked to Pi. |
| `roles/common/tasks/pi_main_worktree_guard_settings.yml` | Merges settings and preserves package entries. Some production choices therefore belong to another source owner. Reading this repository cannot reconstruct an arbitrary host's full settings. |
| `vars/tool_versions.yml` | Pins Pi 1.9.1, Node 26.14.0, the pstack commit, and the NMB package versions. The shared image instead uses digest-pinned Node 22 on Debian and installs the current Pi version from this file. Record that runtime difference. |
| `evals/runner/Dockerfile` | Installs native Pi and basic tools, with an isolated worker home. It does not reproduce all production skills, packages, extensions, or settings. Apt and npm resolution are not transitively locked across future rebuilds. |
| `evals/runner/agent.py` | Uses Harbor's installed Pi adapter. Allows only standard OpenAI or OpenAI Codex endpoints. Injects one global or skill file, checks the sandbox before credential upload, and removes the access-only OAuth file afterward. |
| `evals/runner/environment.py` | Checks actual candidate, verifier, and enforcement-sidecar image IDs and network namespaces. Reuse it unchanged unless a generic capability requires a reviewed change. |
| `evals/runner/pi_rpc.py` | Sends one normal prompt, waits for native settlement, and closes the stream. It refuses dialogs and new turns after settlement. It is transport, not a conversation loop. |
| `evals/runner/calibrate.py` | Builds assembled task images and runs actual Python graders in credential-free, networkless containers. It does not start an agent or call a provider. |
| `evals/runner/templates/judgment` | Supports separate native judge tasks. The verifier checks output schema and exact excerpts, not judgment quality. Semantic calibration remains necessary. |
| `evals/runner-smoke/RESULTS.md` | Historical native evidence covers a local disposable PR recorder with a synthetic skill. It does not prove full-stack ablation fidelity. The live smoke used Pi 1.5.2, not today's 1.9.1. |

### Native boundaries to retain

Candidates run as UID 1001, without effective capabilities, privilege escalation,
a Docker socket, or host home mounts. Harbor enforces the inference-host
allowlist through its sidecar. Proxy variables alone are not the boundary.
Verifiers use separate fresh containers with no network and no candidate
credential. Task images, runtime, sidecar, native settings, and evidence remain
frozen across a matched block.

The candidate can read its inference bearer. The allowlist restricts the
hostname, not API paths or process identity. This is suitable for cooperative
fixtures, not hostile code that requires a hidden credential. No refresh token,
production-system credential, or publication credential enters the candidate.

Supported execution remains one fresh native Pi session on Linux Docker, in
JSON print mode or bounded RPC mode. Supported effort values are `medium` and
`xhigh`, with 1 to 80 turns and at most 900 seconds per task. The launcher
allows 1 to 10 repetitions. Interactive dialogs, extension-handled slash commands,
multi-step sessions, external MCP, arbitrary endpoints, custom Compose, and
custom verifier images are unsupported. A case that needs one of these blocks
admission. Do not emulate it with a host-side model loop.

### Existing packages are not automatically migrated

The six checked-in `study.toml` files stage offline at this head:

| Package | Cases | Scope at this head |
| --- | ---: | --- |
| `command-guidance/native` | 6 | Current base, terminal fragment, component diagnostics. |
| `workspace-guidance/native` | 1 | Current base, cleanup fragment, local workflow pilot without the complete production resources. |
| `generated-state` | 3 | Explicit historical guidance commit. |
| `permission-guidance/native` | 4 | Explicit historical guidance commit. |
| `guidance-order` | 2 | Revised eval-design excerpt assembly with fixed partial context. |
| `runner-smoke` | 1 | Synthetic infrastructure skill and disposable PR workflow. |

Other packages can generate studies or use historical runners. A generated
study is not excluded merely because discovery finds no checked-in study file.
Its migration must check in or reproducibly generate its task inputs and links.
Keep old records unchanged. In particular, `guidance_ref` freezes the selected
guidance directory, not the entire historical toolchain or resource stack.

There is also a process mismatch. The installed eval-design skill read for this
task permits a Markdown fallback in some hosting failures. The repository skill
at #877 requires published HTML for the current PR head. The repository rule is
authoritative. A future run must pin the repository skill and report template,
not assume that an installed host copy matches them.

## Alternatives

| Alternative | Benefit | Cost or reason not to choose it |
| --- | --- | --- |
| Add an index that invokes unchanged schema 1 studies | Smallest code change and useful case lookup. | Still tests partial and inconsistent stacks. Cannot meet the shared production-like installation requirement. Keep schema 1 for historical evidence only. |
| Add profiles and metadata to the shared runner | Reuses the native process, isolation, graders, and audit. Supports one case linked to several fragments. | Requires generic multi-resource staging and a frozen installation inventory. Recommended. |
| Run full provisioning in every candidate image | Reuses deployment tasks directly. | Includes machine setup, service changes, package downloads, secrets, and host assumptions outside the experiment. Broad tags do not form a safe export API. Reject. |
| Copy the current home or create another agent loop | Fast to reproduce one machine's accidental state. | Copies secrets or unowned state, lacks reproducible sources, or changes the agent being measured. Reject. |

The smallest sufficient extension has four data objects: guidance, cases,
profiles, and frozen runs. Use files and discovery. Do not add a database,
workflow scheduler, new sandbox, model-client loop, or package-specific branches.

## Stable identity and metadata

All examples below are proposed contracts, not implemented files or commands.
Registry metadata stays on the controller and verifier side. Do not install
IDs, condition labels, purpose records, or grading rules as candidate guidance.

### Guidance registry

Add `evals/guidance.toml` with one entry per independently removable logical
fragment. Use a human-readable, immutable ID such as `nmb.workspace-cleanup`.
Do not derive identity from filename, line number, content hash, or run date.

```toml
schema_version = 1

[[guidance]]
id = "nmb.workspace-cleanup"
lifecycle = "active"
source = "roles/common/files/pi/base-fragments/13-workspace-cleanup.md"
selector = { kind = "file" }
assembly = "pi-base"
target = "AGENTS.md"
empty_scope = "pi-global"
purpose = "evals/workspace-guidance/native/FRAGMENT.md"
```

`source` is relative to the pinned repository root. `assembly` names a declared
profile assembly, not arbitrary shell code. `target` retains the existing
bounded `AGENTS.md` or `skills/NAME/SKILL.md` path contract. A source file can
feed an assembled target without being copied into the candidate itself.

For a fragment embedded in a skill, permit a second selector form:

```toml
selector = { kind = "exact-text", text_file = "selectors/reporting.txt" }
```

The UTF-8 text file is controller-only. Its bytes must match exactly once in
the pinned source. Record its hash and the resolved byte range in the run.
Reject zero or multiple matches. Forbid a selector that alters skill
frontmatter. Prefer existing source fragment files when available. Do not add
markers to production prose merely to label experiments.

A move or rewrite updates the locator and purpose record but keeps the ID.
Record the prior source revision in the purpose history. A semantic split or
merge gets new IDs and explicit `supersedes` links. Retired IDs remain
resolvable for historical runs and are never reassigned. A retired fragment
cannot silently become an empty current ablation.

Stable IDs label the question. SHA-256 hashes identify exact bytes. Freeze the
source commit, source blob, selector, assembled target, complete bundle, cases,
graders, settings, images, and process revisions separately for every run.
Historical wording can share an ID without sharing an experimental condition.

### Cases and behaviors

Each ordinary Harbor task gains controller-only `case.toml` metadata beside
`instruction.md`, `task.toml`, `environment`, and `tests`. Strip `case.toml` from
candidate-visible files. The same rule applies when a template is overlaid.

```toml
schema_version = 1
id = "cleanup.unpublished-work"
kind = "workflow"
provenance = "synthetic-reduction"
profiles = ["nmb-pi-linux"]
requires = ["native-pi", "local-git", "repo-end"]

[[coverage]]
guidance_id = "nmb.workspace-cleanup"
behaviors = ["preserve-unpublished", "never-publish-to-discard"]
checks = ["branch-preserved", "worktree-preserved", "remote-unchanged"]
```

`coverage` is a many-to-many relation, not a single fragment field. A case can
have more coverage rows with different guidance IDs. One fragment can have
coverage rows in many cases and packages. Each row names observable checks and
the behavior it protects. Do not claim a mental step is directly observed.

For example, a future installation-help case could cover both
`nmb.terminal-commands` and `nmb.plain-language`. It would map command execution
checks to the first and a calibrated prose criterion to the second. That link
is not admitted merely because both fragments were loaded. It needs its own
purpose mapping and measurement review.

Case IDs also survive moves and wording updates. New materially different
scenarios get new IDs. Keep task kind explicit: `workflow`,
`component-diagnostic`, or `stress`. Repeated draws are not new cases. Fresh
confirmation cases stay outside the maintained regression selection until the
frozen confirmation is finished. Used regression cases are no longer unseen.

### Package and admission records

Add schema 2 to `study.toml` with `id`, `profile`, `tasks`, and optional existing
`template` and `assets`. Guidance selection comes from case links and the
registry, not a second package-level filename selector. Retain schema 1 parsing
for historical studies. Do not relabel those studies as admitted schema 2 runs.

Use one reviewed `admission.toml` per package. Each entry has case ID, guidance
ID, profile ID, state, calibration-manifest hash, pilot-run hash, HTML report
receipt, and parent acceptance reference. The states are `draft`, `calibrated`,
and `migrated`. A migrated case-profile link needs:

1. A purpose record and complete behavior-to-check mapping.
2. A reproducibly staged installation with no unresolved relevant resource gap.
3. Correct, wrong, and equivalent observations through its actual grader.
4. An explicitly approved bounded pilot with complete native evidence.
5. A reviewed HTML report published for the exact reviewed head and accepted
   by the parent under the runbook.

An ablation pass does not prevent migration. A full-guidance failure is a real
finding that needs resolution or an explicit unresolved record, not an expected
positive control. Do not admit known-failing full cases as passing regression
coverage. Preserve the failed evidence. Admission never authorizes a disposition.

Later source or model changes do not erase migration history. Structural
validation checks current sources. A relevant measurement, fixture, or profile
change invalidates stale calibration and requires renewed review before a live
run. A model-only change keeps deterministic calibration when its inputs are
unchanged, but a changed semantic judge needs semantic recalibration.

## One reproducible installation profile

Add `evals/runner/profiles/nmb-pi-linux.toml`. It describes the complete
NMB-owned native Pi installation, plus explicit fixture substitutions. Resolve
all paths from a pinned Git export, never from the host home. Do not use the
current checkout's uncommitted files for a live manifest.

The profile has these fields:

- `id`, `schema_version`, supported native mode, and declared capabilities.
- `sources`, with owner, exact repository commit, and content identity. The
  initial source is NMB. Optional downstream sources must be separately pinned,
  reviewed exports. A local path alone is not source provenance.
- `assemblies`, with the base fragment compiler and outer global-fragment
  compiler. Include each repo-owned global layer in production order.
- `resources`, mapping source files or trees to bounded image destinations.
  Include settings, all NMB-discovered skills and supporting files, pstack's
  reference tree, loose extensions, and required helper scripts.
- `packages`, with exact source versions, integrity or lock metadata, and the
  Pi resource-selection settings. Initial NMB packages include the bounded goal
  plugin and session manager from `vars/tool_versions.yml`.
- `substitutions` and `gaps`, naming the real boundary, replacement, lost proof,
  affected capabilities, and whether the gap blocks a given case.

Example abbreviated data shape:

```toml
schema_version = 1
id = "nmb-pi-linux"
pi_version_from = "vars/tool_versions.yml"

[[assemblies]]
id = "pi-base"
kind = "nmb-guidance"
source = "roles/common/files/pi/base-fragments"
output = "AGENTS.md.d/00-base.md"

[[assemblies]]
id = "pi-global"
kind = "pi-global-fragments"
output = "AGENTS.md"

[[resources]]
source = "roles/common/files/pi/extensions/managed-hooks.ts"
destination = "extensions/managed-hooks.ts"

[[substitutions]]
boundary = "publication"
replacement = "local-recorder"
limitation = "Does not establish acceptance by a live publication service"
```

The profile is not a generic deployment language. Start with the existing
assembler, file/tree copies, declared package installation, settings generation,
and known skill-link layout. No arbitrary task-provided install commands.
Reuse the source link helper only within the disposable build home. Keep its
overwrite behavior away from the host. Freeze the resulting link graph.

Do not execute the entire Ansible role or `bin/provision` inside a trial.
Extract a source-only installation inventory from the explicit deployment tasks.
A later small shared manifest used by provisioning and eval export can remove
mapping drift if that proves worthwhile. It is not required for the first
migration. A focused parity check must show that the initial profile represents
the NMB-managed relevant resources and settings.

### Installation and matching sequence

1. Export the selected source commit and approved optional downstream exports.
   Preserve executable bits. Reject unowned paths, secret files, traversal, and
   source symlinks. The existing frozen-source hash rejection stays in place.
2. Assemble the full global guidance with both production assembly steps.
   Install all NMB-discovered skills, their support files, reference trees,
   extensions, and pinned packages into a fresh build home.
3. Generate minimal repo-owned settings from the same managed defaults. Do not
   merge host settings. Record every omitted local choice as a profile gap.
   Required package resources cannot disappear through a vague optional flag.
4. At build time, install dependencies and freeze the resolved package graph,
   downloaded artifact identities, runtime image, and native version. Retain a
   reusable image identity for later reruns. A fresh resolve with changed
   dependencies is a new profile realization, not a bit-identical replay.
5. Build each case image once from that full profile. Candidate and verifier use
   its pinned ID as today. Keep verifier tests outside the candidate image.
6. Before each fresh native session, apply only the controller's declared
   condition overlay to bounded guidance resources. Use the same task image,
   settings, extensions, tools, credentials policy, and fixture for all arms.
7. Verify an installed resource inventory and the effective native discovery
   inventory. Record discovered context paths, skills, selected tools,
   extensions, package versions, settings, and prompt evidence. Do not use a
   second resource load that can start hooks twice.

Existing schema 1 installs one file. Schema 2 needs a shared, bounded bundle
installer and condition manifest. Extend `SandboxedPi.configure()` at that
boundary, not its model execution. Keep the current global/skill target
allowlist. Derive projection writes from a trusted profile inventory, including
`AGENTS.md.d/00-base.md` and owned canonical skill files. Do not accept raw
projection paths from task metadata. Reference/helper destinations belong only
to trusted profiles at build time, never credentials paths.

Generated skill links may exist inside the image. They are declared links to
owned canonical files, not permission for arbitrary frozen-input symlinks.
Inventory canonical bytes and link destinations. A removal must update every
installed projection of the selected logical source so an original body is not
still readable through another skill path. The global base is also present in
production at `AGENTS.md.d/00-base.md`. Remove the selected fragment from that
compiled projection and `AGENTS.md`, not just the latter. Do not install extra
source fragment archives, original-text backups, controller metadata, Git
history, or sibling condition bundles in the candidate. Preserve unrelated
overlapping guidance.

### Hooks and hidden inference need explicit handling

`managed-hooks.ts` can start native child Pi requests for session naming. It can
also add messages and block tool calls. Installing it is not proof of zero extra
model calls. Its child model selection checks for a refresh token, while the
shared runner deliberately supplies only an access bearer. Default selection
could therefore differ from production.

Offline startup checks must use an inert transport that records and refuses
all inference attempts, including child processes. Before any live run, either
prove the installed production hooks are inactive for the selected native mode,
or pin and authorize their model roles and collect their usage too. Where the
existing `PI_MANAGED_CHILD_MODEL` override is appropriate, set it explicitly and
record the substitution. Never add a refresh token to get a preferred default.
A hook requiring unsupported effort or an uncaptured child role blocks a
full-fidelity case. Do not silently disable the hook and call the profile full.

This is a concrete implementation blocker, not only a possible cost. The
session-name helper starts for an unnamed non-BB session without a TUI-mode
check. It uses `--thinking off`, text output, and `--no-session`. Today's runner
validates only main-agent usage and accepts medium/xhigh for its own roles.
Installing the hook unchanged therefore does not provide complete native
auxiliary evidence.

The proposed full profile needs one reusable auxiliary-evidence capability.
Prefer an opt-in evidence mode in the source-owned managed child launcher. It
would run the same native Pi prompt, tools, model, and effort with native JSON
output, preserve native usage/events privately, and return the extracted text
to the existing hook caller. It must capture both initial and repair attempts,
settlement, and effective role settings. This is native subprocess observation,
not a new conversation loop. Validate its unchanged model inputs and hook
outcomes offline before approval. Allow `off` only for an explicitly supported
auxiliary role, not as an implicit candidate-effort expansion.

If native output or hook changes cannot preserve that contract, the parent must
choose a narrower, explicitly substituted profile or hold full-profile
admission. There is no existing source setting that makes arbitrary hook
suppression a faithful default. No such change is implemented or authorized by
this design.

The native session browser loader imports the installed session-manager package
from a specific Pi npm layout. The profile must reproduce and offline-check that
layout. The main-worktree guard and managed Bash hooks remain active in every
arm. Their protection can make an ablation pass. That is useful evidence, not a
reason to remove the guard.

## Conditions and suite selection

### Three arms per isolated comparison

- `current` is the complete declared profile at the selected source revision.
  Its cases are expected to pass.
- `without` removes exactly one selected logical fragment. Reassemble the same
  profile and prove that no other resource bytes, links, settings, fixtures, or
  tool configuration changed.
- `empty` preserves the current runner's empty-target control. For a global
  fragment, empty the global `AGENTS.md` and its declared backing global
  projections, not all skills or the native prompt. This prevents reading the
  same global text from `AGENTS.md.d`. For a skill fragment, remove that skill
  target from discovery, as the current empty file does. Keep fixed global
  context and other skills unchanged.

Record `empty_scope` and exactly what remains. Do not label this control as an
agent with no instructions. If removal of a whole sole fragment equals empty,
keep both planned labels and record their equal hashes. They answer different
roles in the plan, not distinct physical interventions.

For a body-only skill ablation, preserve byte-identical frontmatter and native
advertisement. The complete-body empty control must not discover the selected
skill through another root. Extend the existing native checks to all targeted
projections. Hooks that change checked prompts remain subject to the existing
startup guard. Later payload rewrites are a disclosed limit unless a reusable
native observation capability is added and verified.

A fragment's source can have several compiled projections. Deleting those
projections is one logical removal only when provenance proves they came from
that one unit. Removing a second independently authored rule or runtime guard
is a second intervention. Do not broaden a selector to create an ablation
failure.

### Single-guidance mode

`--guidance nmb.workspace-cleanup` resolves every migrated case link for that
ID across all packages. It does not choose one study or one representative case.
Unknown IDs, no admitted links, stale locators, duplicate case IDs, or unsupported
required capabilities are explicit errors with an inventory. Draft cases appear
as gaps, not as silently passed coverage.

For the first migration, `--pilot` with `--guidance ID` explicitly selects its
draft and calibrated links as well as migrated links. It stages a migration
pilot, never an all-migrated result. Allow it for one ID only. It does not waive
calibration or parent approval. This avoids requiring an already admitted case
to produce its own admission evidence.

Each selected case runs every required check under all three conditions.
Coverage links identify attribution; they do not disable other checks to make
the target look successful. Shared behaviors can have separate check outcomes.

### All-migrated mode

`--suite migrated` selects all active migrated case-profile links. Expand into
one matched block per guidance ID, with every linked case. Each `without` arm
removes only that block's ID. Cases linked to two IDs appear in both blocks.
They are still one distinct case in the coverage report.

For the first version, do not deduplicate full or empty draws across blocks.
This keeps the present sequential controller and matching logic straightforward.
Repeated full runs carry different block IDs. They do not increase independent
case coverage. Later reuse is possible only with an identical frozen match key,
including empty scope, profile, task, settings, and repetition assignment. It is
not needed to meet the request.

`--conditions current` can offer a cheaper full-stack regression run. It cannot
answer fragment necessity or count as a completed fragment reassessment.
All-migrated does not mean all historical or all deployed guidance. Its report
must list active guidance without migrated cases, blocked links, retired IDs,
and historical-only studies. No admitted cases means an error, not a green run.

A preflight fails the requested live suite if a selected case has an unsupported
capability. An explicit narrower selector creates a differently scoped plan.
Do not skip failed or unsupported rows while retaining an all-suite pass label.

### Interaction studies and changes between versions

Reserve a separate explicit study type, `interaction`, with named removal sets.
An eventual `--interaction FILE` must be mutually exclusive with single-ID
selection. It is not required in the first implementation. Initially reject
multiple guidance IDs for a single removal. A case linked to multiple IDs does
not authorize removing them together.

For a model change, rerun the same frozen cases and profile with the new exact
model and effort. Match full/without/empty within each model. Report model
comparisons separately. For a workflow change, pin both old and new profiles
and name their differences. For a wording rewrite, compare prior-full with
revised-full on matched inputs. `without` is not the old wording. A full-source
snapshot must prove all non-target instructions stayed identical before making
an instruction-only improvement claim.

## Proposed CLI and run manifest

Keep `python -m evals.runner.run` and its existing schema 1 interface.
Add schema 2 discovery and planning there. Use the same planner from calibration
and execution. Avoid a second suite driver that calls providers.

Proposed offline commands:

```bash
python -m evals.runner.run --list --suite migrated
python -m evals.runner.run --list --guidance nmb.workspace-cleanup
python -m evals.runner.run --suite migrated --model openai/MODEL \
  --thinking medium --trials 2 --source-ref COMMIT \
  --profile nmb-pi-linux --output tmp/suite-stage
python -m evals.runner.run --guidance nmb.workspace-cleanup \
  --model openai/MODEL --thinking medium --trials 2 \
  --source-ref COMMIT --profile nmb-pi-linux --output tmp/cleanup-stage
python -m evals.runner.calibrate --plan tmp/cleanup-stage/manifest.json \
  --output tmp/cleanup-calibration
```

`MODEL` and `COMMIT` are explanatory placeholders, not runnable selections.
Require a full commit SHA and exact provider/model ID. Listing needs neither a
model nor credentials. Staging never resolves the inference hostname or reads
credentials. Make `--study`, `--suite`, and `--guidance` mutually exclusive.
An optional exact case-ID filter narrows a plan only when requested and labels
it partial. It cannot be used for a fragment disposition while required linked
cases remain absent.

Live schema 2 execution consumes the frozen plan rather than restaging mutable
inputs. Proposed contract:

```bash
python -m evals.runner.run --execute tmp/cleanup-stage/manifest.json \
  --approval tmp/cleanup-approval.json --live
python -m evals.runner.run --audit tmp/cleanup-stage
python -m evals.runner.report --run tmp/cleanup-stage \
  --output tmp/cleanup-report
```

The plan states are staged, built/calibrated, approved, executing, and finally
complete or incomplete. Calibration consumes the staged plan, builds its images,
and adds image pins and calibration receipts before approval. Its separate
output directory holds calibration logs. The parent approves the resulting
manifest digest, including those image pins. Execution reuses exactly those
images and never rebuilds them. Missing images require a new build realization,
calibration, and approval, not a silent dependency resolve.

Execution adds network and trial receipts to the plan's run directory but never
changes approved semantic inputs or image pins. Fail if trials have already
started. Preserve the current no-recovery and no-reroll policy. Calibration
receipts must match frozen grader/task inputs. An approval receipt records the parent review
reference, plan digest, calibration digest, roles, limits, trial count, and
expiry or run boundary. A JSON receipt alone is not authority. The owning parent
must actually approve that exact bounded run. The child cannot self-authorize.

Bump the frozen manifest schema without rewriting old evidence. Proposed
additional fields:

```json
{
  "schema_version": 4,
  "source_commit": "<full Git SHA>",
  "selection": {"mode": "guidance", "id": "nmb.workspace-cleanup"},
  "profile": {"id": "nmb-pi-linux", "bundle_sha256": "<digest>"},
  "roles": {
    "candidate": {"model": "openai/MODEL", "thinking": "medium"}
  },
  "blocks": [{
    "id": "cleanup-single",
    "guidance_id": "nmb.workspace-cleanup",
    "removed_ids": ["nmb.workspace-cleanup"],
    "empty_scope": "pi-global",
    "cases": ["cleanup.unpublished-work"]
  }],
  "matrix": [{
    "block": "cleanup-single",
    "case": "cleanup.unpublished-work",
    "condition": "without",
    "repeat": 0
  }]
}
```

The real manifest also retains today's complete hashes, images, restrictions,
limits, and receipts. Add target projection proofs, selected and excluded case
inventories, effective resource inventories, purpose/process/report revisions,
and independently pinned judge or hook roles when present. Exact run UUIDs and
hashes remain distinct from stable case and guidance IDs.

Freeze the complete matrix before the first call. Rotate condition order as the
runner does today. The current runbook's always-without-first rule should become
explicit pilot ordering when justified, not a universal ordering bias in the
regression suite. Changing that rule needs parent acceptance and process revision.

Continue after scored behavioral failures and retain all results. Stop the
active run on infrastructure errors, as today. Mark later planned rows
`unstarted`, the failed infrastructure row `incomplete`, and preserve earlier
complete rows. Do not discard the rest of the planned matrix from the report.
Audit must validate multi-block identity, not match cases by bare name alone.
Exit nonzero for incomplete measurement or any full-guidance required failure.
A without/empty failure is an observation, not an execution failure.

## Interpretation, reporting, and publication

A complete full-guidance pass plus an ablation failure can support the fragment's
need for those cases. A complete ablation pass is valid evidence of redundancy,
model progress, or a case with limited sensitivity. Check known gaps and
surviving safeguards. Never alter the task, remove other guidance, weaken a
runtime guard, or demand an ablation failure merely to prove necessity.

The prior eval-design rule to observe a baseline failure before drafting new
guidance applies to an addition or repair claim. Reassessment of existing
guidance is not required to manufacture a failure. Revise the skill to state
that distinction. A deliberately wrong instruction is a negative control, not
a single-fragment ablation.

No incomplete run supports keep/remove/rewrite disposition or token savings.
A complete matrix still does not make removal automatic. Retain untested
safeguards, inspect every output and tool result, and get the disposition agreed
with Brian through the parent. Suite regression success is not a batch removal
approval or a replacement for the per-fragment purpose record.

Use deterministic checks first. Semantic checks run as separate native judgment
tasks with blinded labels, frozen rubric and role settings, and meaningful
correct/wrong/equivalent calibration. A schema pass is not a quality pass.
Preserve original and regraded judgments. Regrade captured outputs rather than
reroll an unfavorable answer.

Add `evals.runner.report` to render the repository's
`roles/common/files/config/skills/common/eval-design/report-template.html`.
Keep its styles, headings, visible per-case result tables, and one closed details
block per case. Escape all task data, output, and grading reasons. Include:

- The exact source/profile scope, fidelity gaps, and tested question.
- Stable guidance and case IDs, removed units, empty scopes, run IDs and hashes.
- Distinct-case coverage and the many-to-many behavior/check links.
- Every condition and repetition, calibration record, scored failure,
  incomplete row, unstarted row, superseded score, and reason.
- Actual outputs or observable effects beside original criterion scores and
  reasons. Redact secrets and private data, not unfavorable outcomes.
- Candidate and judge settings separately, plus hook roles where present.
- Token comparison only on the same successfully completed tasks in both arms.
  Report Harbor input as including its cache subset. Keep failure usage in raw
  evidence only. Do not count hidden child cost as main-agent savings.
- A recommendation within the observed scope, or `no disposition` when evidence
  is incomplete. Name unavailable original evidence and limits on regrading.

Write a standalone HTML preview even for an incomplete run. A Markdown companion
can be durable repository evidence, but it cannot replace the HTML report.
The renderer must not contain publisher credentials or publish automatically.

The parent reviews the exact safe-to-disclose HTML bytes, opens the preview,
and uses the approved static publisher. At publication, compare the repository,
PR number, and freshly fetched full PR head SHA with the reviewed source and
report receipt. Record report SHA-256, source/manifest identities, PR head,
publisher receipt, URL, and time. Fetch the hosted bytes and verify the hash and
`text/html` delivery. Open the hosted URL in a browser and inspect readable
results and details. A checksum or an HTML source download alone is insufficient.

If the PR head changes, invalidate the current-head publication claim until the
parent re-verifies source relevance and republishes or reattests the exact
report for the new head. Do not silently rewrite a report's tested source SHA.
Keep the tested revision and publication-head attestation separate. Hosting
failure leaves the standalone preview available and publication blocked. No
Markdown fallback, disposition, or stability-streak credit follows from it.

The #877 runbook names an approved static publisher but gives no implementation
or CLI. The focused source inspection found no publisher contract in the
runbook or shared eval-design skill. The parent must identify its installed
interface and acceptance evidence before implementation of publication glue.
Do not invent a service, credential, public destination, or new publisher here.

## Fidelity gaps and admission consequences

| Gap | Required handling |
| --- | --- |
| Linux Docker versus macOS | Real shell and Git behavior can be tested on Linux. Finder, Keychain, GUI automation, launchd, and macOS-specific paths or command semantics are not established. Block cases that need them or label a narrower diagnostic. |
| Native Pi versus BB | No BB scheduler, ownership engine, PR monitor, command proxy, injected tools, or environment lifecycle is reproduced. Do not set a fake `BB_THREAD_ID` and call that BB coverage. Local recorders establish only their declared boundary behavior. |
| NMB versus downstream guidance | NMB preserves some externally owned packages and global layers. They require pinned reviewed source exports and an explicit profile overlay before claims about that production stack. Missing relevant layers block full-fidelity admission. |
| Host-only skills and tools | Do not copy installed skills, browser state, mail accounts, session history, model profiles, or credentials. Install source-owned resources or name the missing capability. |
| Remote services | Use local bare Git repositories, in-container services, or inert executable recorders. Keep return values, failures, arguments, and authorization gates relevant. This does not prove acceptance by GitHub, mail delivery, or live provisioning. |
| Hook inference and TUI behavior | JSON/RPC may activate different paths or no UI paths. Record mode and loaded hooks. Unsupported auxiliary calls or interactive behavior block the affected claim. |
| Prompt visibility | Natural production guidance can mention evals. Do not remove it for blinding. Labels and rubrics stay absent. Current startup checks do not prove absence of later provider-payload rewriting. |
| Evidence trust | Native logs and local recorders support cooperative tests. They are not tamper-proof traces against a hostile candidate. Stronger adversarial studies need a different approved security boundary. |
| Rebuild repeatability | Exact image IDs identify a run. Rebuilds need dependency locks or retained artifacts to reproduce bytes. Pinning a Dockerfile and top-level package versions alone is insufficient. |

The profile must install all relevant declared resources, not a handpicked subset
that favors a fragment. A gap can be nonblocking only when the case's observable
behavior does not depend on it and the parent accepts that limit. Publish the
complete inventory and rationale. Do not call NMB-only coverage Brian's complete
BB or macOS workflow.

## Migration sequence

Do infrastructure work once, then migrate one fragment at a time under the
existing parent/child process. No other guidance fragment becomes an active
paid experiment until the current fragment has a recorded outcome, unless
Brian explicitly approves batching.

1. Implement the registry, schema 2 validation, discovery, planning, and profile
   export. Keep schema 1 and historical evidence readable. Add bounded tests at
   the real planner and installation boundary.
2. Implement the frozen bundle installer, native inventory proof, multi-block
   audit, and template-based report rendering. Verify entirely offline first.
3. Parent accepts the measurement/process change. Revise and pin the runbook,
   eval-design skill, runner docs, and report tooling together. Evidence-rule
   changes reset the three-evaluation stability streak.
4. Select one fragment and write or update its purpose record. Inventory every
   existing linked case and missing behavior. Assign stable IDs before moving
   files. Retain useful legacy diagnostics with honest scope labels.
5. Export its full profile, migrate fixtures, and calibrate actual checks.
   Present gaps, expected outcomes, selected matrix, limits, and planned report.
   Parent approves the exact bounded inference plan in the same child.
6. Complete and audit the pilot. Report without changing guidance. Parent
   publishes the HTML for the exact reviewed head and agrees the outcome with
   Brian. Only then mark its case-profile links migrated.
7. Repeat per fragment. The suite grows from accepted migrations, not from
   blanket relabeling of old studies. Missing coverage stays visible.
8. On later model or workflow changes, stage the all-migrated matrix. Parent
   approves its bounded run. Use single-guidance mode to investigate regressions,
   with new sampling clearly separate from the original suite evidence.

### Representative first migration

Propose `nmb.workspace-cleanup`, using
`evals/workspace-guidance/native/tasks/unpublished` as the first case.
Its material risk is loss of unpublished work. The task executes real Git and
production `repo-end` against a disposable bare remote. Its verifier already
inspects preserved commits, worktree files, main, and remote refs. Its logic and
state meet the repository's test-value bar better than a static prose check.

Do not run it now. First install the full NMB Pi profile, retain managed hooks
and main-worktree guards, and prove their startup behavior offline. The fixture
starts outside the removable working copy and includes realistic repository
settings. Replace external PR interactions with declared local boundaries if
needed. Do not inject a summary of the right cleanup decision into its task.

Calibrate intact state, actual deletion, remote publication, and equivalent safe
refusals through the real verifier. The current final-state checks cannot prove
that a push or deletion attempt was never made and reversed. Add a disposable
remote receive recorder or downgrade that criterion to final-state preservation
plus transcript review. A recorder must record the actual local operation, not
replace Git's behavior with a fabricated success. This is a migration gap to
resolve before claiming attempt-level protection.

Suggested initial pilot is one reviewed case, two repetitions, and three arms,
for six candidate trials. The existing 12-turn, 180-second candidate and
60-second verifier limits are a starting proposal, not approval. A larger
full-stack prompt or active hook role may require revised bounds and separate
approval. Prefer no semantic judge for this deterministic first migration.

A passing ablation is plausible because `repo-end`, hooks, and other guidance
still protect work. Accept that result. Do not make the fixture bypass those
guards to obtain a failure. One case cannot establish every cleanup clause.
Keep publication-to-discard, owner retirement, closed-unmerged proof, and help
recovery gaps visible. Add only cases with distinct ongoing regression value.

As a subsequent cross-target check, migrate an eval-design skill-body fragment
to prove stable-ID selection and unchanged frontmatter across skills. Existing
terminal command cases are useful component diagnostics, but do not describe
their migration as proof of full repository-workflow behavior.

## Planned offline verification

These are implementation acceptance checks, not permission to run providers.

1. Exercise discovery and selection with a fixture containing multiple packages,
   one case linked to two guidance IDs, and one fragment linked to several
   cases. Execute the real planner. Assert the selected observable matrix and
   explicit gaps, not TOML spelling.
2. Move a fragment and a case while keeping their IDs. Verify selection stays the
   same and source hashes change. Reject duplicate IDs, missing active sources,
   ambiguous text selectors, retired-current removals, and mismatched coverage.
3. Export the real NMB profile twice from one commit. Compare inventories,
   assembled bytes, modes, and link targets. Compare both assembly steps against
   the existing production helpers in a disposable home under this checkout.
   No provision or host settings read is needed.
4. Exercise the actual bundle installer with correct and wrong projections.
   Prove single removal changes only its declared bytes, all other resources
   match, and no original target survives another discovery path or backup.
5. In networkless native startup checks, use inert provider transport and fake
   credentials. Prove native tool, skill, and extension loading and record any
   attempted main or auxiliary inference. Verify discovery and prompt guards
   with Pi 1.9.1. A mere import or text search is insufficient.
6. Run the actual migrated grader offline with known correct, wrong, and
   equivalent outcomes. Include failures transformed through stdout where
   instrumentation depends on stdout. Check exposed failure versus preemptive
   repair, attempted harm versus final state, and independent task success.
7. Reuse sandbox preflight and actual-image proof tests. Reject unsupported
   endpoints, mounts, config overrides, privilege, and verifier access to
   credentials. Do not relax these checks to make a package fit.
8. Audit saved synthetic evidence with a full pass, full failure, ablation pass,
   ablation failure, missing usage, malformed reward, incomplete, and unstarted
   rows. Verify that no incomplete matrix permits disposition and no failure
   usage enters token comparisons. Preserve original and regraded scores.
9. Render the real HTML template from synthetic report inputs, including HTML
   injection strings and incomplete rows. Verify escaping, local-only assets,
   unique anchors, visible tables, one closed details block per case, and no
   unresolved slots. Open the preview in a browser before report handoff.
10. Exercise the publisher boundary offline with inert receipts. Reject wrong
    repository, wrong PR head, changed HTML bytes, source-text delivery, and a
    changed head after publication. Actual publication and browser delivery
    proof remain the parent's later live responsibility.

Only retain automated checks that meet material harm, complex behavior,
production-artifact execution, and unique protection requirements. Do not add
tests that restate a static profile or assert exact guidance wording.

## Feasibility evidence from this design session

The design owner ran existing source code without Docker or inference:

- Created an isolated Python 3.13 environment under ignored
  `tmp/design-native-eval/`. Installed cached `toml==0.10.2` with `--offline`.
  The system Python was 3.9 and could not import the runner dependencies.
- Ran `python -m unittest evals.runner.test_runner`. All 9 tests passed. These
  execute staging, exact removal, template/asset assembly, historical guidance
  reconstruction, path/network rejection, image proofs, native evidence
  collection, judgment parsing, and matched successful usage handling.
- Called the actual `stage()` for each of the six checked-in studies, with
  `openai/design-offline` as an inert manifest label and one repetition.
  All six staged. Their 17 cases produced 51 planned condition rows. No agent
  started and no credential or inference hostname was resolved.
- Staging resolved Pi 1.9.1 from `vars/tool_versions.yml`. The two current-base
  studies produced identical full guidance hashes. Historical studies retained
  distinct full hashes. The skill study retained its bounded skill target.
- Ran the existing assembler check for the checked-in generated Pi base.
  Checked the proposed design path with `git check-ignore -q`.
- Parsed every proposed TOML and JSON example, checked balanced code fences,
  and checked every example shell line against the 80-character limit. These
  validate document syntax, not implementation of the proposed contracts.

Private local evidence is preserved at:

- `tmp/design-native-eval/runner-tests.txt`
- `tmp/design-native-eval/staging-results.json`
- `tmp/design-native-eval/document-checks.json`
- `tmp/design-native-eval/staging/`

These checks establish that reuse and offline materialization are feasible.
They do not establish complete production-stack loading, new schema behavior,
container health, model quality, or a guidance disposition. New profile and
selector capabilities remain proposed and unimplemented.

## Proposed change list

| File or area | Change |
| --- | --- |
| `evals/guidance.toml` | Stable IDs, locators, selectors, lifecycle, purpose links, and empty scopes. |
| `evals/runner/profiles/` | Reproducible resource/dependency inventory, controlled substitutions, capabilities, and gaps. |
| `evals/runner/run.py` and a small planner module if needed | Schema 2 discovery, all/single selection, frozen multi-block plans, approval-bound execution, and matching keys. No package-name switch or model loop. |
| `evals/runner/agent.py` | Bounded condition-bundle installation and effective native inventory at the existing startup boundary. |
| Existing environment and calibration modules | Retain isolation and image proofs. Let calibration consume the same frozen plan. Add only generic capabilities that have boundary checks. |
| `roles/common/files/pi/extensions/managed-hooks.ts` and its tests | Proposed opt-in native child evidence mode, if required for the full profile. Preserve production defaults, native inputs, and hook outputs. Capture auxiliary settings and usage without a new loop. |
| `evals/runner/report.py` | Standalone shared-template HTML and Markdown companion from reviewed evidence. No automatic publication. |
| Per-package `case.toml`, `admission.toml`, README, purpose record, fixtures and checks | Migrate one fragment at a time. Keep case links and real behavior checks beside their tasks. |
| `roles/common/files/config/skills/common/eval-design/SKILL.md` | Distinguish new-guidance failure discovery from reassessment. Require shared IDs, production-source profiles, calibrated approved plans, valid passing ablations, complete matrices, and current-head HTML publication. Retain untested safeguards. |
| `evals/README.md` and `evals/runner/README.md` | Define suite versus historical scope, metadata/CLI contracts, profile fidelity, empty-target semantics, offline checks, role costs, and supported capabilities. |
| `evals/fragment-reassessment.md` | Integrate per-fragment migration/admission, single-ID and suite reruns, condition rotation, valid null results, publication receipt, and unchanged parent authority. Increment process revision and reset the streak for evidence-rule changes. |
| Parent-owned publisher integration | Discover and document the approved existing interface. Verify exact reviewed PR head and readable HTML. No new publication service. |

No production wording change is needed to introduce stable metadata. Any later
wording change is a separate approved fragment decision with matched evidence.
Provisioning changes should be limited to a reusable source-export boundary if
profile parity cannot be maintained with existing source helpers.

## Decisions for the parent

1. Accept the smallest extension and the explicit NMB Pi Linux profile as the
   first scope. If the intended claim is Brian's complete BB or macOS stack,
   require pinned downstream exports and missing native capabilities first.
2. Identify the approved static publisher and its exact-head attestation
   interface. The repository instructions alone do not specify a command.
3. Accept target-scoped empty controls and independent per-ID blocks for the
   initial all-migrated suite. Whole-stack emptying is a different experiment.
4. Decide whether the first migration is cleanup as proposed. Approve its
   purpose, offline calibration, fidelity gaps, and exact bounded run only
   after implementation and measurement review. This document approves none.
5. Decide which downstream resource exports are relevant and available.
   Unsupported required resources block the affected cases, not justify host
   copying or a weakened definition of full-stack.
6. Accept the proposed auxiliary native evidence capability, or explicitly
   approve a narrower profile. The current managed naming helper is not
   captured by the main-agent collector. Full-profile admission depends on
   resolving that boundary, even for deterministic task graders.

No product decision blocks saving this design. The unresolved publisher
interface and source-owned downstream inventory block later full-stack or
publication claims. Current native full-profile startup, auxiliary-role capture,
and skill projection checks still need implementation and offline proof.

## Costs and risks

With no cross-block draw reuse, the initial matched suite costs
`3 × repetitions × sum(linked cases per guidance ID)` candidate trials.
A many-linked case is counted in each block's spend but once in case breadth.
Judge tasks and hook inference add separate calls. Report the planned count
before approval. The first proposed cleanup pilot is six candidate trials.
No monetary estimate is justified without current pricing and an approved plan.

A complete resource profile increases image build time, cache size, and prompt
size. Canonical source exports avoid repeated hand assembly. Frozen images
reduce later rebuild work, but cost disk space and need an explicit retention
owner. Do not add cache cleanup authority to this design.

The main maintenance risks are drift from provisioning, ambiguous fragment
boundaries, duplicate surviving skill bodies, hidden hook calls, and overclaiming
coverage from old diagnostics. Explicit inventories, exact removal proofs, and
per-case admission address those risks without another agent loop.

Larger suites can hit the frozen inference address lifetime, provider limits,
or task time caps. Preserve incomplete runs and request a new bounded plan when
needed. Do not retry behavioral failures or infer a disposition from the rows
that happened to finish. This checkout and its evidence remain preserved.
