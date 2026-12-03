Use these headings for every eval report. Replace the bracketed text with findings from the study. Omit sections that do not apply. Write for Brian: explain study-specific terms when they first appear, but do not define “LLM” or “tokens.” Use the recorded rules, settings, and scores. Mark missing evidence instead of guessing.

# [Study title]

## Summary

### Purpose

[What we wanted to improve for Brian and why this test could answer it]

### Structure

#### Model

[Runner model and thinking level. Distinguish requested settings from effective settings when they differ.]

#### Environment

[Where and how the study actually ran. Describe sandboxing, tools, and stubs if used.]

#### Rounds

##### [Round name or number]

[Purpose, cases, and result of each round. If one round picked a variant and another checked it, explain the difference.]

### Grading

[What evidence was graded, what counted as a pass or earned points, and which checks used code, an LLM, or human review. For LLM judges, give the effective model and thinking level separately from the runner. Note any regrades and preserve the original scores.]

### What changed

[Name the baseline and the exact change for each variant. For a wording change, quote the prior and revised wording. For other changes, identify the code, artifact, or setting tested.]

### Cost

[Difference in input and output tokens on the same tasks passed by both versions. If there are no matched passes, say so.]

### Results

[Table of case outcomes and eligible input/output tokens by round, variant, and repeat. Separate scores from pass or fail decisions. List unfinished runs separately. Name any cases where the change failed, got worse, or tied, and what happened.]

### Decision

[Recommended action, the decision rule, and why the results support it. State any limits that affect the decision.]

## Cases

### [Case name]

#### Purpose

[Behavior tested and when and why the case ran]

#### Details

[What was unique about the case, including the exact task and relevant input. Mark missing inputs. State what an example shows before giving its details.]

#### Grading

[How this case was graded and what counted as a pass or earned points. Refer to the shared grading settings and note any differences.]

#### Results

[Table of results by round and variant. Keep this table visible.]

#### Run outputs and grades

[In HTML, use one collapsed `<details>` section under each case. Inside, group runs by round, variant, and repeat. Include the actual output or observed behavior for each run beside its original grade and grading reasons. If a run was regraded, show both grades and why they differ. Mark missing outputs, unfinished runs, and redactions explicitly. Exclude secrets, private data, and provider reasoning. Where collapse is unavailable, put the same material under the case or link directly to its run records.]
