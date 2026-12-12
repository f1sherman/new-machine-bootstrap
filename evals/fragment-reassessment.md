# Evaluate one guidance fragment

Process revision: 1.

Use this runbook to review existing guidance after a model or workflow change, or to test new guidance. A **guidance fragment** is one independently removable unit of deployed instructions. Leave controls enforced by code in place.

## 1. Select the fragment and record its purpose

The parent starts one dedicated BB child with its own worktree. Supply the source commit, exact fragment or insertion point, deployment target, inventory, related work, and setup limit. Do not start a second fragment until the first has a recorded outcome. Do not batch without Brian's approval.

The child creates or updates the fragment's Markdown record beside its study. Use these sections:

- **Identity:** Stable ID, source path and exact boundaries, deployment target, and source revision. Use the same ID after a rewrite or move.
- **Purpose:** Trigger, expected behavior, harm or extra work without it, evidence for the purpose, and overlapping instructions and runtime guards. Cover each material rule, not just the current wording.
- **Evaluation plan:** Runnable study and checks, cases mapped to the purpose, pass criteria, coverage gaps, repetitions, and execution and tuning limits.
- **Runs and decision:** Exact effective settings and input hashes, report links, approved disposition, and shipping evidence. Preserve earlier results when the plan changes.

The parent and Brian agree on the purpose and evaluation plan if they do not already exist or need to change. A missing history is not proof of no purpose. If the purpose is obsolete, document why and ask Brian to approve removal without inference. Check for surviving rules first. For example, removing a cleanup command does not retire the need to preserve unpublished work. This early exit does not count as a full evaluation.

## 2. Approve the measurement

Read the [eval rules](README.md), [runner contract](runner/README.md), and `eval-design` skill. Use native tasks and the shared runner. Keep production credentials and side effects out of the task. Show known-correct, wrong, and equivalent behavior through the actual grader offline. Keep purpose, grading rules, and condition labels out of the candidate's task.

Freeze the agreed plan, cases, checks, settings and limits before inference. Record exact condition and fixture hashes. Pin the candidate model to the requested model, or the latest available Sol at medium for the default Pi workflow. Pin judge settings separately if used. Reserve fresh cases before tuning. The parent reviews the calibration, isolation and run limits and explicitly approves paid inference in the same child. No approval means no paid run.

## 3. Finish the comparison

Run without the fragment first. Then complete the matched comparison against current guidance and an empty target. For new guidance, compare the version containing it against the unchanged prior version; keep the empty control distinct unless it is physically the same input. Keep all other instructions, runtime guards, tasks, tools and grading fixed. Verify effective settings in native records.

Require a grade and usable evidence for every planned row. A scored failure is evidence; a missed start, missing grade, or exhausted run without a complete result is not. Preserve all attempts. Diagnose and fix setup or measurement issues before deciding. Regrade saved outputs if the grader was wrong. If a changed design or limit requires fresh inference, get approval for a new bounded comparison and label it separately. Never replace a scored failure with a retry. If the agreed bounds cannot deliver a complete evaluation, report the blocker and leave the guidance unchanged.

## 4. Recommend and report

- If the version without the fragment passes all required checks, check for gaps that could hide a material failure. Fill those gaps before recommending removal.
- If the fragment is needed and the guided version fails required checks, tune within the agreed limit. Compare rewrites to the prior wording on the same plan and confirm on fresh cases. Do not weaken checks to make a rewrite pass. If no wording passes, report the result, leave production unchanged, and stop for Brian's decision.
- If needed guidance passes all required checks, ask Brian whether to tune it for lower token use. Keep the evaluation fixed and compare tokens only on matched successful tasks. A rewrite must improve on the prior wording and preserve required passes.

The child returns a reviewed, standalone report built from the `eval-design` HTML template, runnable fixtures and evidence. Show all rows, including calibration, failures and incomplete attempts. The parent verifies the report in a browser and arranges publication through the approved static HTML publisher. Verify the hosted page renders and link it for the reviewed PR head before requesting a disposition. If hosting is blocked, provide the standalone HTML in BB and name the blocker. A Markdown companion does not satisfy the HTML requirement or count toward the streak.

## 5. Agree, ship and count

The parent asks Brian to approve the disposition before shipping. The child does not edit production guidance, publish, merge, provision, or retire worktrees. The parent records the report and decision, ships approved changes through the normal PR workflow, and verifies the shipped state. For an approved keep with no production change, record the decision and close the evaluation.

Count three consecutive full evaluations with published reports and agreed dispositions under the same effective process. Record the runbook, skill, runner and report tool revisions. A change to what counts as evidence, a pass, approval, or a publishable report resets the streak. A case change or grader repair that applies the same agreed rule does not, but the affected evaluation must finish. Early exits and unresolved evaluations do not count.
