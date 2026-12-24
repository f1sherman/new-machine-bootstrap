# Guidance evals

Use the [shared runner](runner/README.md) for new fragment evals and migrations.
Legacy runners remain historical evidence until migrated. They do not meet the
new execution contract merely because they already use Docker or Harbor.
For a new or existing guidance fragment, follow the
[guidance evaluation runbook](fragment-reassessment.md). It defines the purpose
record, approval gates, report delivery, and the three-evaluation stability check.

## Execution contract

Test normal user tasks through the full agent workflow, not only its final
answer. Start with a representative repository snapshot and the request the
user would actually make. Let the agent discover context, load skills, use
native tools and reach the authorized observable outcome. Record which real
tasks and failure modes the sample covers and what it leaves out. Supplied
context followed by a drafting request is a component diagnostic, even when
run in a container. Report those results separately from workflow trials.

- Run the actual agent, including its model client and native tools, inside the
  task container. A host-side conversation loop with sandboxed tools is not an
  equivalent implementation.
- Live model evals require authorized provider inference. You may use the shared
  runner's [inference credentials](runner/README.md#stage-execute-audit) if they
  meet the task's credential constraints. The evaluated process can read them.
- Deny general network access. Allow only the chosen OpenAI inference hostname
  through Harbor's enforced network policy. Proxy environment variables alone
  are not enforcement.
- Confine task side effects to fresh, disposable fixtures and local service stubs,
  regardless of which credentials the eval uses. Keep production-system
  credentials and hooks on live systems out of the eval. Never connect an eval
  to a real project, mail account, publication service, or provisioning target.
- Run the candidate without root privileges, effective capabilities, a Docker
  socket, or host configuration. Keep agent and verifier in separate containers.
  The verifier starts with no network and receives sanitized artifacts, not a
  live candidate process or its credential.
- Build dependencies before execution. Freeze the image identity, native agent
  version, context, tasks, verifier, infrastructure, and model settings for the
  whole matrix. Refuse unsupported capabilities instead of weakening isolation.
- The shared runner controls execution, isolation, conditions, evidence, and
  report format. Eval packages own tasks, fixtures, and checks. Adding a package
  must not require editing the shared runner or adding a suite-name switch.
  Change infrastructure only for a reusable capability, with a boundary check.

## Package and guidance conventions

Each package has a `study.toml`, a README with the question and decision rule,
and ordinary Harbor tasks. The maintained schema 2 suite uses stable guidance
and case IDs, many-to-many coverage, an installation profile, and explicit
migration admission. See the [suite contract](runner/README.md#maintained-native-suite).
Draft links need a single-ID pilot; historical studies are not automatically
admitted. Unsupported or empty selections fail explicitly.

Historical schema 1 `study.toml` points to a guidance-fragment directory,
one selected fragment, and the task directory. An optional full-commit
`guidance_ref` pins historical guidance after a fragment leaves production;
condition labels then refer to that frozen baseline, not today's guidance.
An optional template supplies
common task files; case files override it, then optional assets install shared
or study-specific helpers. Paths are relative to the study file. Use shared
Dockerfiles and task defaults when they fit instead of copying them per case.
The shared calibration launcher exercises each assembled verifier without
inference; see the runner documentation.

A fragment can have multiple studies. Different studies can reuse the same
Harbor tasks. Each comparison removes exactly one fragment. A maintained case linked to two
IDs runs in two separate blocks, not one simultaneous removal. Stable identities
survive moves and rewrites; frozen source and run hashes identify exact bytes.
Purpose records, coverage metadata, and grading rules remain controller-only. A study
covering interactions needs a separate, explicit design; it must not be labelled
an isolated effect of either fragment.

Always run matched current guidance, current guidance minus the selected
fragment, and an empty-guidance control. The runner assembles the files with
`bin/assemble-guidance` and checks that removal changes only that fragment.
The empty control still receives Pi's built-in prompt. Fixed repository context,
when needed, belongs in the task fixture and stays identical across conditions.
The selected guidance is installed at the native Pi agent's global `AGENTS.md`
path by default. A study can instead select the bounded `skills/NAME/SKILL.md`
target while keeping global instructions and other skills fixed in the image. No fragment IDs, study labels, or grading rules are added to that text.

## Design and grading rules

Before paid execution, read the installed `eval-design` skill and write:

1. The observed problem, intended behavior, and decision the study could change.
2. Case provenance: historical reduction, synthetic case, or stress case.
3. Observable task and policy checks, expected controls, repetitions, time/turn
   limits, and the reason the cases are relevant.
4. Known limits, redundant safeguards, and conditions for retaining guidance.
5. The candidate selection and confirmation plan below, if the study will
   choose guidance.

Use organic tasks. Put tested policy in the guidance condition, not reminders
in the task. Keep study names, judge criteria, and alternative conditions out of
the candidate's environment. Do not remove natural production wording just to
hide the fact that instructions mention evals. Document this blinding limit.

Execute known-correct, known-wrong, and equivalent behavior through the actual
verifier before relying on it. Prefer observable artifacts and tool transcripts
to self-reported compliance. Distinguish attempts, final state, and task success.
Final-state inspection alone does not detect a prohibited change later reversed.
Grade instructions and generated artifacts as untrusted input; never run
candidate-provided hooks or scripts with verifier privileges.

Follow the `eval-design` skill for model roles and exact run settings.
Calibrate semantic judges, blind condition/model labels, and inspect all outputs
against their decisions. A new judge backend is a shared capability, not a
reason to create a second agent loop. The shared runner supports deterministic Harbor verifiers and separate native
judge tasks. Use the shared judgment template for paid semantic judgments; its
schema verifier does not establish semantic correctness. Multi-step sessions
remain unsupported.

These rules adopt pstack's organic tasks, blinded judgments, transcript review,
and small verifiable units. pstack's multi-model arena is a separate question
from a matched one-model fragment ablation. Do not pool the two as one result.
References: the vendored pstack `poteto-mode/playbooks/eval.md` and
`principle-explain-the-number/SKILL.md`.

## Evidence and decisions

### Select before confirmation

Before generation, freeze the baseline, eligible variants, separate sets of
selection and confirmation cases, required checks, and token measure. Set the
quality thresholds and the minimum benefit that would justify more tokens.
Include plausible lower-cost variants. A one-sentence removal can be both a
candidate and a check of that sentence's effect when the cases can expose
what it protects. Keep unlisted variants and controls out of selection.

On selection cases, require complete matched results and a pass on every
required check for the candidate. Correcting a scored baseline failure can
show a benefit. If a variant removes text that directs a safeguard, verify
that the safeguard still works. Leave runtime guards in place.

Compare tokens on the same passing trials for all variants in the cost
comparison. Prefer the lowest matched token cost among eligible variants
that meet the quality thresholds, unless a costlier variant shows the benefit
set in the plan. Do not advance a cheaper variant on a tie if coverage or
sample size is too limited to detect a material regression.

Freeze the choice before running confirmation on fresh cases. Use those
results only to check the chosen variant against the baseline and the frozen
acceptance criteria. If confirmation fails or is incomplete, do not promote
the variant or pick a replacement from those results. Reserve new, unseen
cases for confirmation in any later round.

### Apply the evidence

Recommend a new or rewritten instruction only when matched evidence shows a
meaningful benefit attributable to the instruction over unchanged guidance.
Define the intended benefit and acceptance criteria before running. Passing
scores, ties, and inconclusive results do not show added value. An efficiency
claim also requires preserving task quality and safety. If the change does
not meet the criteria, revise it, repair deficient measurement, or drop it.
Calling the proposal a safeguard does not waive the evidence requirement.

For an addition, compare against guidance before the addition. For a rewrite,
the baseline must contain the prior wording. The `without` condition removes
the selected fragment; it does not restore the old wording. Run matched studies
with frozen candidate and prior guidance snapshots that differ only in the
instruction under test. `guidance_ref` pins the whole snapshot, so check the
other guidance is identical. Keep tasks, verifiers, image, model settings,
limits, and repetitions fixed. Compare the two `current` conditions and report
the ablations and empty controls separately. If some inputs cannot be matched,
report that gap instead of treating removal as the baseline for improvement.

Every requested task result is complete, incomplete, or a scored behavioral failure.
Missing task, role, isolation or grading evidence and malformed verifier output
are incomplete, never passes. New native plans separately report cost completeness:
independently corroborated normal naming cancellation may leave an accepted task
grade with unknown auxiliary usage. Unknown is never zero and blocks matched
total-cost/savings claims. Unexplained auxiliary errors still fail closed; see
the [runner contract](runner/README.md#maintained-native-suite). Keep unstarted planned rows visible without a
grade. Capture auxiliary hook calls and their effective roles and usage too;
missing child evidence is incomplete, not a token saving. Preserve earlier rows if a later trial fails.
Never reroll a behavioral failure to replace it in the same study. Keep and
label development failures while reviewing the study. Fixing a grader does not
justify regenerating an unfavorable candidate answer. While artifacts remain
available, use Harbor's verifier-only regrade and record both the original
scores and the new verifier's identity.

Read every candidate's tools, results, and final reply before publishing a
conclusion. Keep raw transcripts, usage, frozen inputs, native results, and
receipts under the ignored output directory. Use `--audit` to check the saved
run without Docker or inference. It verifies evidence; it is not regrading.
Review raw material for secrets and private content before publication. Commit
runnable cases, plans, criteria and tooling, never historical results. Keep
run-specific narrative, arguments and generated reports under ignored `tmp/`.
Raw evidence is temporary, not a permanent archive. Keep it in the ignored
`tmp/` directory through review and any needed regrading. It need not be copied
or retained when the worktree is retired. A later rerun is a new sample, not a
replay of the original trial. Record any exception that requires retention.

Use the `eval-design` skill's [HTML report template](../roles/common/files/config/skills/common/eval-design/report-template.html)
for every study report. Publish the reviewed HTML through the approved static
report publisher and verify that the page renders before linking it for the
current PR head. Retain only the hosted standalone HTML as the historical
record, including input hashes, failed attempts and remaining limits.

Report behavior by case and condition. Compare tokens only for matched trials
that both succeeded. Keep failure usage in raw audit artifacts, not savings
reports. Harbor input tokens include its cached-input count; do not add cache
again. State the usage scope and distinguish candidate and judge costs.

An incomplete evaluation does not justify a guidance disposition. Follow the
[runbook](fragment-reassessment.md) to close material gaps, agree on the decision
with Brian, and ship. Leave runtime guards in place.
