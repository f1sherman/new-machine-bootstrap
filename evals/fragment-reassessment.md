# Evaluate one guidance fragment

Process revision: 3. This revision separates task validity from cost completeness;
reset the three-evaluation streak when it is accepted. Infrastructure work is not
a fragment evaluation.

Use this runbook to review existing guidance after a model or workflow change, or to test new guidance. A **guidance fragment** is one independently removable unit of deployed instructions. Leave controls enforced by code in place.

## 1. Select the fragment and record its purpose

The parent starts one dedicated BB child with its own worktree. Supply the source commit, exact fragment or insertion point, deployment target, inventory, related work, and setup limit. Do not start a second fragment until the first has a recorded outcome. Do not batch without Brian's approval.

The child creates or updates the fragment's Markdown record beside its study. Use these sections:

- **Identity:** Stable ID, source path and exact boundaries, deployment target, and source revision. Use the same ID after a rewrite or move.
- **Purpose:** Trigger, expected behavior, harm or extra work without it, evidence for the purpose, and overlapping instructions and runtime guards. Cover each material rule, not just the current wording.
- **Evaluation plan:** Runnable study and checks, cases mapped to the purpose, pass criteria, coverage gaps, repetitions, and execution and tuning limits.
- **Decision:** Link the externally hosted HTML report and record the approved disposition and shipping reference. Put effective settings, input hashes and all results, including earlier attempts, in the report only. Follow the [retention rules](README.md#evidence-and-decisions).

The parent and Brian agree on the purpose and evaluation plan if they do not already exist or need to change. A missing history is not proof of no purpose. If the purpose is obsolete, document why and ask Brian to approve removal without inference. Check for surviving rules first. For example, removing a cleanup command does not retire the need to preserve unpublished work. This early exit does not count as a full evaluation.

## 2. Approve the measurement

Read the [eval rules](README.md), [runner contract](runner/README.md), and `eval-design` skill. Use native tasks and the shared runner. Keep production credentials and side effects out of the task. Show known-correct, wrong, and equivalent behavior through the actual grader offline. Keep purpose, grading rules, and condition labels out of the candidate's task.

Freeze the agreed plan, cases, checks, settings and limits before inference. Record exact condition and fixture hashes. Pin the candidate model to the requested model, or the latest available Sol at medium for the default Pi workflow. Pin judge settings separately if used. Reserve fresh cases before tuning. The parent reviews the calibration, isolation and run limits and explicitly approves paid inference in the same child. No approval means no paid run.

## 3. Finish the comparison

Complete matched current, exact single-fragment removal, and empty-target runs.
The maintained suite rotates condition order across cases and repetitions. Do not
impose a universal without-first order on regression runs. For new guidance, compare the version containing it against the unchanged prior version; keep the empty control distinct unless it is physically the same input. Keep all other instructions, runtime guards, tasks, tools and grading fixed. Verify effective settings in native records.

Require a grade and usable evidence for every planned row. A scored failure is evidence; a missed start, missing grade, or exhausted run without a complete result is not. Preserve all attempts. Diagnose and fix setup or measurement issues before deciding. Regrade saved outputs if the grader was wrong. If a changed design or limit requires fresh inference, get approval for a new bounded comparison and label it separately. Never replace a scored failure with a retry. If the agreed bounds cannot deliver a complete evaluation, report the blocker and leave the guidance unchanged.

## 4. Recommend and report

- If the version without the fragment passes all required checks, check for gaps that could hide a material failure. Fill those gaps before recommending removal.
- If the fragment is needed and the guided version fails required checks, tune within the agreed limit. Compare rewrites to the prior wording on the same plan and confirm on fresh cases. Do not weaken checks to make a rewrite pass. If no wording passes, report the result, leave production unchanged, and stop for Brian's decision.
- If needed guidance passes all required checks, ask Brian whether to tune it for lower token use. Keep the evaluation fixed and compare tokens only on matched successful tasks. A rewrite must improve on the prior wording and preserve required passes.

The child returns a reviewed, standalone report built from the `eval-design` HTML template, runnable fixtures and evidence. Show all rows, including calibration, failures and incomplete attempts. The parent verifies the report in a browser and arranges publication through the approved static HTML publisher. Verify the hosted page renders and link it for the reviewed PR head before requesting a disposition. If hosting is blocked, provide the standalone HTML in BB and name the blocker. A Markdown companion does not satisfy the HTML requirement or count toward the streak.

## Maintained native-suite migration

Keep the stable identity and purpose locator in `evals/guidance.toml`. Add
controller-only `case.toml` coverage to ordinary Harbor tasks and a schema 2
`study.toml` for the migration. A case can protect several guidance IDs. Each
selected ID gets an independent block with all linked cases and all their checks.
No multi-ID removal is supported by this interface.

Use `--suite migrated` for every accepted link in the selected profile, or
`--guidance ID` for every accepted link to one ID across packages. Unsupported
capabilities, missing sources, duplicate IDs, and empty selection are errors.
Historical schema 1 studies remain historical; do not relabel them as migrated.
Use `--pilot --guidance ID` to include draft links for the first admission.

Stage from a full source commit, calibrate the frozen plan, and show the parent
the actual calibration and exact matrix before inference. The approval receipt
pins that calibrated manifest, roles, count, and expiry; a file is not authority
without the parent's actual approval. Execution reuses the approved image IDs.
Never rebuild or replace a started draw. Keep every original score when regrading.

The initial profile is NMB-owned native Pi Linux, not Brian's complete host or BB
stack. Both production global assemblers, canonical skills and links, packages,
and runtime guards remain installed. Exact removal also changes backing copies.
Record profile gaps and explicitly pinned auxiliary naming calls. New frozen
`task-cost-v1` plans separate behavioral results from cost. A settled native task
with verified roles, isolation and substantive grading keeps its original grade
when independently corroborated normal naming cancellation leaves usage unknown.
Missing or contradictory task evidence and unexplained auxiliary errors remain
incomplete. Unknown usage is never zero and blocks matched total-cost and savings
claims, not an otherwise valid task grade. Keep behavioral status, cost status,
original checks and cancellation evidence visible. Earlier plans and reports keep
their original contract; do not reclassify historical attempts.

A package's `admission.toml` starts with draft links. Mark a link migrated only
after complete actual calibration, accepted native fidelity, a reviewed complete
pilot, and a published HTML report for the reviewed PR head. Record calibration,
pilot and report hashes, publication receipt/head, and parent acceptance. Passing
ablations are valid observations and do not prevent admission. They do not
authorize removal. Keep untested safeguards and uncovered purposes visible.

Render a standalone preview with `python -m evals.runner.report`. The parent
reviews its bytes and readable content, publishes with the approved static
publisher, and records the source hash, publisher receipt, and freshly verified
PR head. Publisher normalization need not preserve byte equality. A changed head
needs renewed attestation. No publication or complete pilot means no admission.

## 5. Agree, ship and count

The parent asks Brian to approve the disposition before shipping. The child does not edit production guidance, publish, merge, provision, or retire worktrees. The parent records the report link and decision, ships approved changes through the normal PR workflow, and verifies the shipped state. For an approved keep with no production change, record the decision and close the evaluation.

Count three consecutive full evaluations with published reports and agreed dispositions under the same effective process. Record the runbook, skill, runner and report tool revisions. A change to what counts as evidence, a pass, approval, or a publishable report resets the streak. A case change or grader repair that applies the same agreed rule does not, but the affected evaluation must finish. Early exits and unresolved evaluations do not count.
