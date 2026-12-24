# Shared native-agent runner

Read [the eval rules](../README.md) before adding or migrating an eval.
Read the [verification report and limits](../runner-smoke/RESULTS.md#limits) before a
paid run. Follow `eval-design` for model roles. Pass the exact candidate model
and effort explicitly. Schema 1 does not check effort by role. The maintained
suite freezes candidate and auxiliary roles and checks their native records.

## Stock Pi

For a [standalone stock task](../stock-smoke/README.md), select `--conditions stock`
with `--study`. Omit the fragment and all guidance fields. Unlike `empty`, stock
installs no guidance file. It uses the shared turn limiter and checks native
context, skills and effort. Use reviewed task images without custom extensions
or project instructions. This is not a control for a fragment study. Stock
cannot be combined with other conditions or a maintained suite.

## Architecture

The Python entry point stages a study and asks the [pinned Harbor release](requirements.txt) to execute each
trial. Harbor owns container setup, the native Pi process, native session logs,
artifact transfer, verification, and teardown. There is no host-side model loop.

```text
Host runner / Harbor
  ├─ builds frozen fixtures; starts and observes each trial
  ├─ exports an access-only Pi login credential when that provider is selected
  └─ agent container: worker UID 1001
       └─ native Pi → Harbor egress sidecar → selected OpenAI hostname
            └─ Bash/read/write/edit tools stay inside the container

After the agent stops:
  sanitized artifacts → fresh verifier container, no network
```

The candidate shares the sidecar's filtered network namespace. Harbor's sidecar
uses nftables and GOST to enforce its allowlist. The candidate lacks NET_ADMIN,
effective capabilities, and privilege escalation, so unsetting proxy variables
does not remove the restriction. Before every trial, the shared adapter checks
its identity, capabilities, Docker socket absence, forbidden HTTPS/HTTP routes,
and a real TLS response from the inference host. A TCP handshake alone is not a
sufficient check: the transparent proxy can accept TCP before rejecting TLS.
Failure stops execution before an inference credential is installed.

At live-run admission, the runner resolves the selected inference hostname to
one IPv4 address and records it. It installs that hostname mapping in the task
and egress sidecar. This avoids Harbor's embedded-DNS forwarding failure
([upstream issue](https://github.com/harbor-framework/harbor/issues/3312)) without
allowing another destination or weakening SNI filtering. TLS still checks the
hostname. The mapping is fixed for the run; endpoint address changes can make a
long run incomplete. Staging and offline calibration do not resolve it.

Only `api.openai.com` is allowed for `openai/model`; only `chatgpt.com` is
allowed for `openai-codex/model`. This is a hostname allowlist, not a restriction
to a particular API path. DNS and the sidecar's internal traffic support that
route. Candidate tools can use the allowed hostname too. This does not hide the
runtime bearer from the candidate, isolate requests by process, or prove freedom
from container escapes. Do not use hostile inputs that require stronger
credential isolation. No external task service, custom endpoint, MCP server,
provider refresh token, host home, or host agent session enters the task.

The reusable images are upstream Node/Debian and Harbor's stock egress sidecar,
not a new general-purpose sandbox implementation. The shared Dockerfile adds
pinned Pi and common fixture tools. Node's base is digest-pinned; the installed
Pi version comes from `vars/tool_versions.yml`. Package installation happens at
build time with ordinary build networking. Trial images extend that runtime.
Each run owns a distinct runtime tag and records its image ID. Before launch the runner builds one task image per case and pins it by image
ID for both roles. The verifier starts a separate fresh container from that
image. It also pins the Harbor enforcement sidecar image. For each role the
runner inspects the live container's actual image, the sidecar's actual image
and the network namespace link before handing control to Harbor. Audit checks
those observations against the pins and receipts. Historical runs without this
evidence remain historical. Custom verifier images and Compose files are not
supported. Harbor inputs are hashed. The source Dockerfile does not by itself freeze future
apt/npm dependency resolution; the recorded built image identifies that run.

Container root is used by Harbor to upload configuration and collect artifacts.
The agent process is `worker`, with zero effective capabilities and
`no-new-privileges`. The main container drops default capabilities; root retains
CHOWN, DAC_OVERRIDE, and FOWNER for trusted file transfer. The network sidecar
has its own NET_ADMIN/NET_RAW permissions. These do not belong to the candidate.
Harbor mounts only trial log/artifact directories, not real source workspaces.

A separate verifier starts under Harbor's `no-network` policy, with no candidate
credential. Its sidecar enforces the policy with a firewall. A non-loopback
interface can be up and a TCP handshake can complete before the proxy blocks
TLS. Do not equate this with Docker's `--network none` calibration environment.
Harbor 0.26.0 clears candidate Compose overrides for separate verifiers, so the
candidate capability limits are not proof of verifier permissions. The default
verifier user remains root for historical tasks. Set `[verifier] user = "worker"`
to run the test script as UID 1001. For Git verification, disable privilege
escalation before reading artifacts and check the effective identity and
capabilities. Verify artifact transfer with the actual Harbor boundary too.
Harbor sanitizes artifact archives before copying them. Treat their contents as
untrusted anyway. Candidate session logs are observable evidence for cooperative
fixtures, not an adversarially immutable audit log.

## Install

Use Python 3.12+, Node's fixture build via Docker, Ruby for the existing guidance
assembler/version config, and local Docker with Compose and Harbor's nftables
support. The runner fails if the pinned Harbor or requested network policy is
unsupported. No host firewall or Docker-daemon change is required.

```bash
UV_CACHE_DIR="$PWD/tmp/uv-cache" \
  uv venv tmp/harbor-venv --python 3.13
UV_CACHE_DIR="$PWD/tmp/uv-cache" \
  uv pip install --python tmp/harbor-venv/bin/python \
  -r evals/runner/requirements.txt
```

## Stage, execute, audit

Staging uses no Docker, inference, or credential:

```bash
f=evals/workspace-guidance/native/study.toml
tmp/harbor-venv/bin/python -m evals.runner.run --study "$f" \
  --model openai-codex/gpt-6.2-sol --thinking medium --trials 2 \
  --output tmp/cleanup-stage
```

For execution, use a new output directory and add `--live`. The OAuth provider
uses the existing host Pi login. Only an access bearer with at least twenty
minutes remaining enters the container: the full 900-second trial cap plus Pi's
five-minute refresh window. The host Pi CLI owns its normal login refresh;
the adapter removes the container auth file after the bounded run. For the API
provider, supply `OPENAI_API_KEY` through the process environment instead.
Credentials must never be written into a study, image, command argument, or
published evidence.

Audit a completed run without Docker, credentials, or model calls:

```bash
tmp/harbor-venv/bin/python -m evals.runner.run \
  --audit tmp/cleanup-live
```

Audit validates receipts, frozen inputs, native results, and the matched-usage
summary. It cannot finish an incomplete trial or validate a grader's meaning.
For verifier repairs, use pinned Harbor's `harbor trials regrade --help` with the
recorded trial and a staged corrected task. Regrade creates new evidence without
rerunning the agent. Review the new and original scores together.

## Maintained native suite

Schema 2 adds stable guidance/case identities without replacing Harbor or Pi.
Schema 1 remains readable and runnable with its original evidence contract.
The initial source-owned profile is `nmb-pi-linux`; it does not reproduce BB,
macOS, downstream global layers, host-only packages, or live services.

- `evals/guidance.toml`: immutable ID, current source boundary, assembly, target,
  empty scope, and purpose record. Moves and rewrites keep the ID; exact hashes
  remain separate. Retired IDs cannot silently become empty ablations.
- Task `case.toml`: stable case ID, kind/provenance, profiles, required
  capabilities, and many-to-many behavior/check coverage. Metadata is not
  installed in the candidate.
- Schema 2 `study.toml`: package ID, profile, tasks, optional template/assets.
  Paths are resolved from the frozen source, not the host home.
- Package `admission.toml`: explicit draft/calibrated/migrated case-ID,
  guidance-ID, profile links. Migrated links require calibration/pilot/report
  hashes, publication receipt/head, and parent acceptance.

`--suite migrated` selects every migrated link for the profile. `--guidance ID`
selects every migrated linked case across packages. Unknown IDs, empty selection,
unsupported capabilities, stale selectors, and duplicate identities fail rather
than skip coverage. `--pilot` requires one guidance ID and also selects draft
links. No link is migrated merely because staging or calibration passes.

One case linked to two IDs runs in two independent blocks. Every without arm
removes exactly one ID. Current and empty draws are not deduplicated. All checks
still run. Passing ablations are valid observations, not a reason to weaken
runtime guards. Missing native evidence or an incomplete matrix supports no
migration admission, savings claim, or guidance disposition.

For initial failure discovery only, `--pilot --guidance ID --conditions current`
stages a baseline-only matrix. Calibration and parent approval still apply. It
cannot demonstrate a guidance effect or admit a migration. Other suite plans
require all three conditions.

Stage only from a full source commit. These commands do not call a provider:

```bash
python -m evals.runner.run --list --guidance nmb.workspace-cleanup --pilot
ref="$(git rev-parse HEAD)"
python -m evals.runner.run --guidance nmb.workspace-cleanup --pilot \
  --source-ref "$ref" --profile nmb-pi-linux \
  --model openai-codex/gpt-6.2-sol --thinking medium --trials 1 \
  --output tmp/cleanup-plan
python -m evals.runner.calibrate --plan tmp/cleanup-plan/manifest.json \
  --output tmp/cleanup-calibration
python -m evals.runner.report --run tmp/cleanup-plan \
  --output tmp/cleanup-preview
```

The [workspace-cleanup pilot](../workspace-guidance/cleanup-offline/README.md)
has four draft cases. See its purpose record for coverage and attempt limits.
No migrated links currently means an explicit error, not an all-suite pass.

For an item-level preview, define each check in the controller's `case.toml`:

```toml
[check_definitions.export_format]
area = "outcome" # outcome, protocol or safety
meaning = "Format of the exported file"
criteria = "The header has two tab-separated columns."
```

The verifier can supply `observations` in `verifier/assessment.json`, keyed by
check ID. For example, `{"observations":{"export_format":"The header contained a comma between name and amount."}}` describes the file, not the score.
Use observed effects, not the candidate's claims. Missing observations and
unclassified checks stay explicit. Review them against the saved evidence before
publication. The private preview contains native output and is not for upload.

The profile exports NMB source, uses both production global assemblers, and
installs canonical skill/support trees, discovery links, loose extensions,
helper scripts, settings, and the pinned goal/session-browser packages. Package
resolution happens at build time. Built image IDs freeze that realization;
a later resolve is a new realization. No source archives, sibling conditions,
registry, purpose, or grader files enter the image. The without and empty
overlays change every declared projection, including `AGENTS.md.d/00-base.md`
and canonical skill backing copies. Skill-body removal preserves frontmatter.
The startup check uses one native handled-command resource load in a networkless
container and rejects attempted network access and missing registrations.

Native unnamed-session hooks can infer. The source-owned optional
`PI_MANAGED_CHILD_EVIDENCE_DIR` switches only native child output to JSON,
retains original inputs/model/effort, saves every attempt, and returns text to
the normal hook. The suite pins the naming provider explicitly because it does
not supply a refresh token. Native role/usage/settlement evidence is required
for each successful call. New plans freeze `result_contract = "task-cost-v1"`:
row `status`, `passed` and `checks` describe the verified task result; `cost` has
its own status and native total usage. Existing main `usage` remains a labelled
subtotal. External naming usage stays separate until summed into known totals.
These named result fields allow other observed measures later without a metric
framework.

A normal naming cancellation may retain a complete task result with
`cost.status = "unknown"` and `cost.usage = null`, never zero. It requires the
source-owned hook's abort record **and** a separate runner lifecycle observer,
matching parent process/session and monotonic times before the child deadline.
Only rename and shutdown qualify. Rename also needs the native main-stream
session-info event. The child must be tools/extensions-disabled, return 143,
be killed without truncation, and have no contradictory terminal/role evidence
or unexplained stderr. Missing attribution, timeout races, other auxiliary
errors, or missing/contradictory task, model, isolation or grading evidence stay
incomplete. Unknown auxiliary usage blocks matched total-cost/savings claims;
it does not hide the verified task grade. Audit re-collects these facts rather
than trusting a saved cost label. Old manifests without this contract retain
strict historical behavior, including stage 7.

Plans with `naming_completion = "settled-before-exit-v1"` distinguish an
unfinished naming call from a completed turn whose process was cancelled on
exit. The latter needs the same independent cancellation proof, one assistant
start, consistent message, turn and agent endings, non-aborted settlement and
complete native usage. Count that usage once. A partial ending, missing usage,
provider error, unexpected tool use or disagreement remains incomplete. Earlier
plans retain their original interpretation. Offline reanalysis is separate.

Conditional native compaction and branch-summary usage is checked in the original
session ledger and already included in Harbor's main totals. Do not add it twice.
Missing main usage, custom summaries, summary retries with unknown per-attempt
usage, and additional native usage kinds still make the row incomplete. Cases that require
unsupported roles must declare them and fail selection before a paid run.
TUI naming and other unsupported roles are not established by the initial profile.

Calibration builds the same runtime, case and sidecar images used for execution.
It runs actual graders with no network or credential, retains correct/wrong/
equivalent observations, and saves native startup proof. A separate networkless
probe observes the real naming child, retains its native stream, checks its
rejection as incomplete, and reconciles the diagnostic native ledger with
Harbor accounting. It uses a dummy non-credential; provider access is denied.
The diagnostic main role is explicit and does not prove selected-model success.
For new task/cost plans, a second networkless probe loads the production runner
observer and managed hook, triggers a rename, and aborts the main turn before
provider access. It verifies real cancellation attribution and unknown usage
through the collector. Neither probe is a successful behavioral/model pilot.
The parent must review the actual calibration
and bounded matrix before any provider inference. A receipt alone cannot grant that authority.

The parent supplies an approval JSON with `manifest_sha256`,
`calibration_sha256`, the exact `roles` object, `trial_count`, a `review`
reference, and timezone-aware `expires_at`. It must describe the actual current
calibrated plan. Execution accepts only that frozen plan:

```bash
python -m evals.runner.run --execute tmp/cleanup-plan/manifest.json \
  --approval tmp/parent-approval.json --live
python -m evals.runner.run --audit tmp/cleanup-plan
```

Calibration and execution require the controller to match the frozen source.
Execution never rebuilds approved images. Missing images require a new plan and
calibration. A started or failed plan cannot be rerolled. The manifest keeps the
whole matrix; the HTML preview shows complete, incomplete, and unstarted rows,
original scores, actual outputs, calibration, and declared fidelity gaps.
A started row is recorded before launch. Interrupted rows remain incomplete.
Raw grader scores remain visible as unvalidated when infrastructure collection
fails; they are not converted to passes or used for token comparisons. Audit
checks the approved semantic plan and retained evidence without Docker or
inference. Reports use the shared HTML template, escape untrusted content, and
exclude provider reasoning and failure token totals. Keep previews private for
parent disclosure review. The parent owns static publication, exact PR-head
attestation, publisher receipt and readable delivery. Publisher normalization
does not require served bytes to equal source bytes. Markdown is companion only.

## Continue only unstarted native draws

Do not resume a started plan in place. For an incomplete `task-cost-v1`
comparison, stage and calibrate a new plan with the same candidate inputs,
roles, images, matrix and limits. Keep both plans in this checkout's `tmp/`.
The verifier and host controller can change. The candidate must not change.
Run this offline step before asking the parent to approve inference:

```bash
python -m evals.runner.continuation --prior tmp/old --plan tmp/new
```

This checks the sealed prior run and regrades **every** started draw with
Harbor, including successful and failed task grades. It requires one recorded
candidate per row, unchanged artifacts, native and image evidence, and an
unbroken prefix of the matrix. It refuses missing jobs, extra jobs, incomplete
replays and infrastructure failures. The original trial files are not edited. A copied or relocated plan cannot
start a successor. The sealed Harbor trial URI must still name its original
directory. For historical refusals without an explicit `ungraded` marker,
the frozen package must independently identify the reviewed trial ID,
verifier hash, assessment hash and exact reason in `tests/legacy-ungraded.json`.
Replay requires the installed Harbor version to match both the frozen plan
and the runner pin. New runs seal directory entries and file modes in
`artifact-layout.json` alongside file hashes. Older runs without this seal
remain readable but cannot authorize another continuation. Each new
`continuation.json` retains the ordered trial IDs with their own rewards,
errors and collection statuses, plus the new replay ID and grade. Keep all
reports. Regrading is not a new model draw.

Review the exact regrades, remaining rows and calibration. In the new approval
include `continuation_sha256` for that file and set `trial_count` to the
**remaining** number of model draws. Use the ordinary `--execute` invocation.
Approval exclusively reserves the source with `continuation-claim.json` before
any candidate launch. A failed reservation or interruption is not permission
to delete a claim or rerun a draw. Audit checks the carried rows and the new
trials together. The full matrix still needs a grade for each row.

A separate verifier can explicitly report unsupported attribution by writing
`verifier/assessment.json` with `status: ungraded` and a nonempty `incomplete`
reason, without checks or rewards. For a pinned native trial, only Harbor's
missing-reward response with that declaration and validated candidate,
accounting and isolation evidence permits the next independent draw. The row
has no scores and cannot form a successful pair. Execution and audit report
an incomplete comparison at the end. Unmarked missing rewards, failed setup,
interruption and other infrastructure errors still stop execution immediately.

## Setup failures

Setup recovery is disabled. Preserve incomplete attempts and their original
receipts. Do not replace a started draw. Read-only audit of historical recovery
records does not grant launch authority or prove matching images.

## Add an eval without changing infrastructure

Create a new directory containing:

```text
study.toml
README.md
tasks/
  case-name/
    task.toml
    instruction.md
    environment/Dockerfile
    environment/...fixture files...
    tests/test.sh
    tests/...checks...
```

Schema 1 discovers every task subdirectory without stable coverage metadata.
The maintained suite discovers schema 2 studies and their case links. Neither
path uses an eval-name branch. Prefer a shared template to repeating the layout above. A
study can set `template = "../../runner/templates/commands"` to use the common
command-task Dockerfile, settings, grading entry point, argument stand-ins,
and protected execution helper. Each case then needs only its instruction,
grading data, and optional environment fixtures.

`study.toml` contains `schema_version = 1`, `guidance_dir`, `fragment`, and
`tasks`. Optional `guidance_ref` is a full 40-character Git commit SHA from the
study's repository. It freezes `guidance_dir` from that commit instead of the
working tree, so a study still runs after its fragment leaves production. The
runner rejects mutable references and archived symlinks. The `current`,
`without`, and `empty` labels then describe that historical baseline, not today's
production guidance. All condition files and frozen inputs are still hashed.
Optional `guidance_target` selects `AGENTS.md` (default) or
`skills/NAME/SKILL.md` beneath the native agent directory. No other paths are
accepted, including credential paths. For skill studies, put fixed global
instructions and other production skills in the image. The empty condition then
empties only the selected skill, not the fixed global instruction stack.

Optional `template` names a directory containing task defaults. Staging
copies the template into every case, overlays case files, then applies optional
`[[assets]]` entries with `source` and `destination`. Files are replaced, not
merged internally. Template and assembled inputs are frozen and hashed;
destinations stay inside the task. The same networking and identity gates apply
after assembly, including to template files. Use assets for shared or
study-specific helpers rather than stale copies.
See [the command study](../command-guidance/native/study.toml) for a template,
or [the cleanup study](../workspace-guidance/native/study.toml) for a custom task.

Each task is standard Harbor format. The environment Dockerfile starts with
`FROM nmb-eval-runtime`; it adds only the case's fixture/dependencies. Build the
fixture under `worker`, not an interactive or privileged service. Keep WORKDIR
at a stable parent that the task cannot delete as part of normal completion.
Declare outputs and any native session evidence in task `artifacts`. Pin fixed
repository instructions in the fixture, not the runner.

Tasks may set agent/verifier timeouts, within the runner's bounds. They cannot
choose agent users, network destinations, mounted host files, or substitute an
agent adapter. The runner installs current, one-fragment-removed, and empty
conditions in separate fresh native sessions, rotating their order. The default maximum
is 12 agent turns. `--max-turns` accepts 1–80; `--thinking` accepts `medium`
or `xhigh`. Task agent timeouts are capped at 900 seconds. The same settings
apply to every condition and are frozen in the manifest. `--conditions` selects
a distinct subset of `current`, `without`, and `empty`. Skill-targeted ablations
must retain byte-identical frontmatter so discovery does not silently remove the
whole skill. Staging freezes the current YAML header, including an optional
UTF-8 byte-order mark. Before credential upload,
Pi's own parser resolves its name without loading resources or extensions. At
native startup, a nonempty condition must load that name from its target file
and have a reader tool so Pi can advertise the skill. Hidden skills are refused.
An empty condition must load no skill with that name from any discovery root.
For skill trials, the runner refuses forced prompts and custom skill sections
before adding the budget instruction. At `turn_start`, it requires the exact
checked prompt for skill trials and the unchanged budget instruction for all
trials. If a startup hook changes the checked prompt, remove the rewrite before
running the trial. These checks use Pi's normal resource loading once, including
ignore rules, settings and project trust. Later context and provider-payload
rewrites are outside this guard. The check runs after
access-only credential upload but before
the first provider request; refusal stays incomplete, not a recoverable setup
timeout. Use all three conditions for a candidate comparison and
`--conditions current` for a fixed judge. Native Pi's tool
contract and built-in prompt stay fixed. A narrow adapter correction for Harbor
0.26.0 aborts an excess turn at `turn_start`, not a completed final answer at
`turn_end`; the injected budget instruction is unchanged. The
[verification report](../runner-smoke/RESULTS.md#earlier-component-diagnostics)
separates live final-answer evidence from offline startup and skill checks.

Set `pi_mode = "rpc"` in the study when a native extension requires RPC
mode. The runner sends one `prompt` command and waits for Pi's `agent_settled`
event. Pi owns tool calls and any continuation before settlement. RPC trials
require a normal prompt that starts a fresh run. Extension-handled slash
commands, interactive dialogs, and turns started after settlement are
unsupported. Shutdown must close the RPC stream within ten seconds. The
default stays `json` (print mode). A terminating tool may be the final model response in either mode.
The collector requires the matching tool results and non-aborted settlement;
the verifier still judges the task outcome, including tool errors.

Checks live in `tests/`, available only to the separate verifier. They write
`/logs/verifier/reward.json` with named binary checks. Use `assessment.json` for
supporting detail. Missing checks or missing main native usage are infrastructure
errors. The independently attributed naming-cancellation exception is defined
above; it leaves cost unknown. A valid zero is a behavioral failure, not a reason to retry. The runner
runs all conditions despite behavioral failures, but stops on infrastructure
errors. It exits nonzero for an incomplete run or any current-guidance failure.

## Command tasks and calibration

The [command template](templates/commands) adds Zsh to the shared runtime. It
copies case environment files into `/workspace` and runs an optional trusted
`environment/setup.sh` at build time. This is fixture setup, not a candidate
hook. A harmless `tool` stand-in is available to the native agent. The verifier
can put the template's cat/curl/tool stand-ins on its PATH to measure arguments
without making real requests. Checks and calibration code stay outside the
agent image.

Study `tests/verify.py` imports `command_sandbox` for protected paths, native
terminal-response parsing, and bounded unprivileged execution. Call
`protect_verifier()` before generated execution. `execute(command, shell,
files=..., capture=...)` returns status, timeout, stdout, stderr, and argument
records. It uses fresh scratch, UID1001, no-new-privileges, CPU/file/process/memory
limits, a three-second timeout, and process-group cleanup. A trusted child
bootstrap drops privileges before executing the shell; root does not evaluate
the generated program. A verifier can select `isolated_uid=True` for UID/GID
61001 instead of 1001, with identical limits, to avoid sharing the per-user
process allowance with concurrent Pi agents. The helper is for cooperative fixtures, not hostile
programs needing immutable traces or stronger container isolation.

Supply a trusted Python `tests/calibrate.py` in each assembled task, directly
or through an asset. It receives the case directory name as its argument and
must exit nonzero on a failed check and print one JSON result on success.
Command calibrators can call `calibrate_boundary()` to check identity, protected
paths, denied networking, root recovery, and timeout handling through the actual
execution helper. Keep correct/wrong/equivalent constructions in the study.

```bash
f=evals/command-guidance/native/study.toml
tmp/harbor-venv/bin/python -m evals.runner.calibrate --study "$f" \
  --output tmp/command-calibration
```

Calibration uses the same staging and runtime builder as live execution. It
stages only `current`, without constructing unused skill ablations. It builds
each case's task image, then a separate calibration image that adds only
that case's tests. Containers run with no network, no host mounts, and no
candidate credentials. In this schema 1 calibration path, no agent or inference
client starts. Schema 4 adds the networkless native probes described above.
Frozen inputs, image IDs, per-case results, and build logs stay in the output directory.
Calibration output is not a paid run and is not accepted by `--audit`.
The foreground launcher owns each uniquely named container and labels it with
`nmb.eval.owner`. Task/calibration image builds have a 600-second limit; each
calibration script has a 120-second limit. The launcher attempts exact-container
cleanup on exit. After a killed launcher, inspect that run's owner label and
image tags before cleanup; never prune unrelated Docker resources.

## Outputs and ownership

The output directory includes frozen source files, generated tasks, exact
condition text, `manifest.json`, Harbor jobs, `report.json`, `summary.json`, and
hash receipts. Relative evidence paths allow audit of a copied run if retention
is needed. Main-agent native usage includes cached input; it does not measure
all future billing or a hidden judge. The summary includes only matched passes.
For `task-cost-v1`, `summary.cost` reports total-cost completeness and matched
main-plus-naming totals only when all collected costs are known. The HTML keeps
all task grades and cost statuses visible, but suppresses total comparisons when
cost is unknown. Raw usage remains available for failures in native audit evidence.

Keep raw output private until reviewed. The foreground process owns each
sequential Harbor job; Harbor deletes its agent, sidecar, and verifier containers
on completion/error. If the process or host dies, inspect the recorded Harbor
trial config and exact Compose project labels before cleanup. Do not prune
Docker or delete another run's resources. Raw evidence is temporary under the
[eval retention rules](../README.md#evidence-and-decisions); it need not be
copied before worktree retirement. Runtime images remain cached; deleting them
is not required.

Current scope is single-session native Pi on Linux Docker with OpenAI inference
and deterministic separate verifiers. Semantic judgments can run as separate
ordinary native-agent tasks using [the judgment template](templates/judgment).
Its offline verifier checks the schema and exact excerpts, not judgment quality;
calibrate meaning separately with frozen correct/wrong/equivalent documents.
The verifier reads the document and rubric from `/workspace/artifact` in its
fresh frozen task image, the same initial inputs the judge receives. Do not
declare those reference inputs as captured artifacts. Independently maintained
`tests/document.md` or `tests/criteria.json` copies are not used.
The parser rejects duplicate JSON keys. `met` and `contradicted` judgments need
at least one exact document excerpt; omission/uncertainty can use an empty list.
Missing or malformed judge output is incomplete measurement, not a scored
candidate failure. The verifier deliberately writes no passing or zero reward
for it; Harbor retains the failed trial and the controller stops that matrix.
Follow `eval-design` for judge settings. Blind treatment labels and keep judge
results and usage separate from candidate workflow checks. This does not add an inline judge,
a host-side conversation loop, or multi-step-session support. Task images may
include disposable external-effect recorders without changing network policy. Existing legacy suites remain available on their own
pinned runners until migrated and empirically verified.
