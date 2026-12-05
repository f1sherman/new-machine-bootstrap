---
name: eval-design
description: Use when designing, running, or interpreting LLM evals or ablation studies.
---

# Eval design

## Model roles

Use the latest Sol at `medium` effort for candidates and the latest Sol at
`xhigh` effort for semantic judges, including judge calibration. Deterministic
checks use code and no model. Before launch, resolve “latest Sol” to an exact
provider/model ID. Pin the ID and effort separately for each role in commands,
configuration and frozen evidence. Check the effective settings in native
records; do not assume the runner selects effort by role. Report a blocker if
the harness cannot use the required settings. A judge schema check does not
measure judgment quality. Preserve historical results with their original model
and effort labels; a new judge produces a separate regrade.

## 1. Define the question

State the behavior, baseline, and observation that would support the claim.
Identify the historical instruction whose failure the change is meant to fix.
If an intermediate revision already fixes it, compare both revisions separately.
An ablation failure is not evidence of improvement over either baseline.

Separate functional correctness from policy compliance, response format, and
infrastructure health. For example, intact arguments and an 80-character line
limit are different outcomes. A combined score alone can hide that difference.

