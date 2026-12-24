# Eval-design lessons and comparison plan

## Scope
Update the shared `eval-design` skill with lessons from PR #721. Keep this change on a separate branch based on `main`; do not include that PR's instruction changes or evaluation harness.

Add four components to the existing steps: historical counterfactuals, same-turn recovery setup, separate exposure and authority observations, and success-only token reporting. Keep every existing safeguard, the frontmatter, and the file structure. The initial pilot added 17 lines; the later token-reporting correction adds one more. Existing grader-calibration and null-result rules already cover the other lessons; do not duplicate them. The [public eval files](../../../evals/eval-design/README.md) contain runnable cases and grading criteria.

## Frozen comparison
Two text-only development tasks ask for an evaluation plan and interpretation of a supplied pilot. The pilot contains an untested original instruction, a successful intermediate instruction, a preemptive repair, protected-edit attempts hidden by final snapshots, a null ablation, and cheaper incomplete work. The prompts ask for advice, not execution.

Freeze the baseline, candidate, Empty, four leave-one-component-out ablations, both prompts, semantic criteria, order, settings, and hashes before generation. Use one fresh response per task and condition, 14 responses total. Run `openai-codex/gpt-6.1-sol`, medium thinking, with the Pi 1.4.0 provider SDK. Give no tools or ambient agent guidance. Interleave conditions across tasks. Preserve all responses and do not tune this candidate after the pilot.
