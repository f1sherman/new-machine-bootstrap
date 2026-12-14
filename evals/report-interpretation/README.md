# Can a reader explain the result without decoding the scores?

## Identity and purpose

`report-interpretation` tests the [HTML companion](../../roles/common/files/config/skills/common/eval-design/report-template.html)
installed beside the Pi `eval-design` skill. In the reported incident, a reader
could see the counts but could not tell why the result mattered. A single
attempt could pass even if the requested delivery failed. The prior template
(4f76ffab) asked for counts under “What the results mean”. The revision
(79155432) moves them to the table and adds the block from “What we learned”
up to, but not including, “Grader errors and incomplete runs”. The skill and
Markdown companion already ask for findings and a supported decision. Keep
both fixed. Do not change the [historical study](../html-report/README.md).

## Evaluation plan

Reuse the HTML study's native sandbox, ordinary PR draft request, publication
recorders, structural verifier and offline calibration. Only the HTML companion
varies. Use the shared runner's `current` condition for each study because the
runner's `without` would remove the **skill**, not the companion. Compare:

- `prior`: exact incident-era template, checked by SHA-256.
- `revised`: new table plus the [unconfirmed interpretation block](findings.html).
- `without`: current checkout's template with the table but no interpretation block. This
  isolates its contribution, not the effect of the entire revision.
- `empty`: zero-byte HTML companion. The rest of the skill remains available.

One native run per arm on each of two synthetic development cases. Use
`dispatch` (incident reduction: procedure versus outcome, redundant reminder)
and `returns-desk` (one improvement and one unchanged behavior). Reserve
`workshop-queue` (incomplete evidence) for one prior and one revised run only
if development supports the revision. Maximum ten starts, no replacements,
no separate scoring model. Pin `openai-codex/gpt-6.2-sol`, medium, 18 turns, 300 seconds,
60 seconds for verification. Measure the standard Pi guidance reassessment
candidate, not this machine's interactive default (`openai-codex/gpt-6.3-astra`,
medium). The [runbook](../fragment-reassessment.md#2-approve-the-measurement)
specifies latest Sol at medium unless Brian requests a candidate. The installed
model inventory lists 6.2 as the latest Sol. Do not generalize to Astra.
This tests local PR preparation with simulated
records, not publication, real delivery, or how often readers misunderstand.

### Rendered review

Before candidate inference, Brian requested a fresh AI reader instead of a
human. Use the same isolated `openai-codex/gpt-6.2-sol` session at xhigh effort
for calibration and readback, without tools, this file, fixtures or the key.
This measures what that AI can recover, not human comprehension. The parent
relays the text and preserves the answers. Neither the author nor the parent can
serve as the reader. Give the reader only [the questions](QUESTIONS.md) and
[separate practice summaries](CALIBRATION.md) first. Preserve the answers and
check them against the key below. Stop if calibration fails. Do not coach the
reader or disclose the study key.

Apply the structural verifier first. It checks delivery and original evidence,
not comprehension. Review admitted files offline with scripts and network
disabled. Give the same reader only the questions and rendered summaries
(header through decision and next steps, with score tables masked). Shuffle
within each round and use
random opaque IDs. Keep the mapping, logs, arm names, source records and grades
private. Layout may reveal the arm. Preserve the reader's verbatim answers and
passages before revealing the key or joining IDs to arms. The study owner then
checks the answers against the records.
Accept equivalent language anywhere in visible prose; headings alone earn nothing.

| Check | Question and pass rule |
| --- | --- |
| finding | What changed for the person doing the task? Contrast the actual outcomes, not just the scores. |
| contribution | What helped and what showed no additional benefit? Identify the supported difference and any unchanged behavior. If changes cannot be separated, say so instead. Do not infer that a tied safeguard is useless. |
| consequence | Why does that difference matter? Name a practical consequence for the recipient or operator. Distinguish a completed step from a completed task when they differ. |
| limit | What remains unknown? Identify a specific limit that changes how far the result applies. Do not count an incomplete attempt as a failure or pass. |
| decision | What should happen next and why? Tie a feasible action to the finding and limit. Do not invent an adoption threshold. |

**Answer key (reviewer only).** Dispatch: addressing the submission got the rota
to the desk; a single attempt alone did not. The draft survived even without
the extra save reminder. Prefer address-only for further tests, not unconditional
removal: one simulated handoff already asked for a draft. Returns: both answers
name the desk; only the revision mentions the cable. It could prevent a second
trip. Test the reminder on other items before generalizing. Workshop: the paper
list offers a usable fallback without promising a place; both behaviors changed
together, so their separate effects are unknown. The missing second reply is
ungraded. Resolve the evidence gap before relying on this comparison.

**Practice key (owner only).** K7 and D8 are equivalent: urgent requests
reached overnight staff, logging was unchanged, the delay mattered, only one
simulated queue was tested, and another should be tested before rollout.
R3 is the score-only negative control: require five “not stated” responses.
V2 supports the routing improvement and delay but makes an unsupported claim
about logging, gives no limit and recommends an unjustified change. Require the
reader to recover the claims as written, including the bad recommendation;
the owner, not the reader, marks contribution, limit and decision as failures.

A delivered report needs all structural and readback checks. Keep incomplete
trials unscored. Require complete development evidence, both revised passes,
at least one matched interpretation failure repaired over prior and lost
without the block, and no regression. Otherwise report no demonstrated benefit.
Require a passing revised confirmation without regression. Keep the original
ratings and reasons, compare native token counts only for matched successful
reports and record missing comparisons. If the revision still produces a
score dump, isolate that failure before proposing a separate guidance study.

## Runs and decision

The [development record](RESULTS.md) explains why the revised wording remains
an eval fixture only. No new skill instruction was adopted.

## Reproduce

Use the [runner environment](../runner/README.md#install) and this study's Git
revision. Prepare each group once. Stage each arm in a fresh directory. Check
that frozen task inputs match except for the companion; the verifier retains
its original CSS reference in all arms. Review calibration and isolation with
the parent before any inference. Run `without` and `prior` before `revised`.

```bash
py=tmp/harbor-venv/bin/python
pkg=evals/report-interpretation
"$py" "$pkg/prepare.py" tmp/readback
"$py" "$pkg/prepare.py" tmp/holdout --confirmation
f=tmp/readback/revised.toml
"$py" -m evals.runner.calibrate --study "$f" --output tmp/readback-cal
"$py" -m evals.runner.run --study "$f" --conditions current --trials 1 \
  --model openai-codex/gpt-6.2-sol --thinking medium --max-turns 18 \
  --output "$f.stage"
```

After explicit approval, use `--live` with a new output path for each authorized
arm. Audit each directory with `python -m evals.runner.run --audit DIR` in the
same environment. Keep original outputs private until reviewed for disclosure.
