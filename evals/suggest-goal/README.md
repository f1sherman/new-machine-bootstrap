# Session goal suggestion evals

These cases check that `/z-suggest-goal` drafts a complete command for remaining
work and declines a goal when the task is already complete. They test the skill
body without ambient project guidance or tools. The drafted command is the
requested product, not advice about a separate coding workflow. They do not test
live goal creation, subsequent checklist updates, BB rendering, or permission
enforcement. No goal or checklist file is created while drafting.

## Runnable inputs

- `cases.json` contains the tasks and semantic grading criteria.
- `baseline.json` stores the original skill and its hash. Generation needs no
  historical Git objects, including after a squash merge.
- `prepare.mjs` reads the current production skill and builds the full condition,
  an empty-policy control, the pre-checklist skill, and five leave-one-paragraph-out
  ablations.
- `../eval-design/experiments/suggest-goal.json` is the frozen runnable fixture.

## Re-check the current skill with fresh model calls

Use Node, the managed Pi AI library, and an existing `openai-codex` login.
No agent session or tools are started. Fresh calls use subscription tokens.
The fixture pins the model and settings; a missing model or login is a blocker,
not permission to substitute a different one.

```bash
node evals/suggest-goal/prepare.mjs
mkdir -p tmp
f="$HOME/.pi/agent/npm/node_modules"
f="$f/@earendil-works/pi-ai/dist/compat.js"
node evals/eval-design/run.mjs suggest-goal \
  --output tmp/suggest-goal-recheck --sdk-module "$f"
```

Use a new output directory on each run. `prepare.mjs` checks the paragraph
boundaries so a changed skill cannot silently produce mislabeled ablations.
Review and commit the regenerated fixture with a skill change. The runner
freezes inputs and hashes before generation, captures incomplete runs, and stops
on infrastructure failure without automatic retries.

A fresh reviewer rates `tmp/suggest-goal-recheck/review-packet.md` without seeing
condition labels. Save JSON with an `items` array, each containing the response
`label`, integer `scores` from 0 to 2 for every criterion, and a `reason`.
An answer passes only when generation completed and every criterion scored 2.

```bash
node evals/eval-design/score.mjs \
  tmp/suggest-goal-recheck tmp/suggest-goal-ratings.json \
  > tmp/suggest-goal-recheck/scored.json
node evals/eval-design/report.mjs \
  tmp/suggest-goal-recheck/scored.json
```
