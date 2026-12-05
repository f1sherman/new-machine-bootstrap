# Match evaluation settings to normal work

## Summary

### Purpose

Brian needs evaluation results that reflect the settings he uses for coding and review. The old skill told the agent to use the latest Sol at extra high for semantic review. In both cases, that rule overrode a different reviewer profile. The shorter replacement told the agent to match each role's production settings. It passed all four trials with the replacement.

This is a setup diagnostic. It measures the model IDs and thinking levels written to a local queue file. It does not start coding or review jobs or measure their quality. The coding job's Sol 6.2 medium settings happen to match the old rule, so only the reviewer settings distinguish the two versions here.

### Structure

#### Model

Native Pi 1.8.0 ran `openai-codex/gpt-6.2-sol` at `medium` in every completed trial. The native session records confirmed both settings. A deterministic verifier scored the queue file. It did not use a model. The semantic reviewer mentioned in a queue file did not run.

#### Environment

Harbor 0.26.0 ran one fresh Linux Docker task per trial. Pi used its native `bash`, `read`, and `write` tools. Harbor allowed access to the inference host only. A separate verifier ran without network access. The task image and network control image matched across variants within each round. The image included synthetic project files and settings. It did not include the rest of Brian's managed Pi configuration. Each trial had a 12-turn limit, a 180-second agent timeout, and a 60-second verifier timeout.

#### Rounds

1. **Pilot (P).** All five completed trials saved the right settings, but none opened the skill. The sixth trial had no result after the command wrapper's 300-second limit. The pilot tested profile copying rather than the skill's effect. The revised task asks for an eval and adds the normal skill pointer when the skill is available. No pilot result was replaced.
2. **Selection (S).** The baseline missed both reviewer fields twice. Both replacements passed twice. We selected the shorter one before running confirmation.
3. **Confirmation (C).** The baseline missed both reviewer fields twice on a new project and reviewer profile. The selected replacement passed twice.

### Grading

The verifier checked the queue entry, candidate model, candidate thinking level, reviewer model, and reviewer thinking level, in that order. A pass requires `11111`. `11100` means the ticket and both coding fields match, but both reviewer fields differ from the profile. The queue entry check includes the top-level keys. The role checks require both role keys and exact values. We reviewed the completed native tool traces and replies. Only the queue file, not the reply, determined the grade.

Three offline calibrations ran the same grading code, once for the pilot and once per revised case. It accepted the correct JSON and equivalent JSON with different whitespace and key order. It rejected missing input, duplicate keys, and each of the four independent model or effort mismatches. No scores were regraded.

### What changed

[B, baseline](https://github.com/f1sherman/new-machine-bootstrap/blob/0083d565c41f6192a308df04a87a9a81658a5bec/roles/common/files/config/skills/common/eval-design/SKILL.md) uses this policy:

> Use the latest Sol at `medium` effort for candidates and the latest Sol at
> `xhigh` effort for semantic judges, including judge calibration.

K, compact, replaces that policy with:

> Match each role’s production model and effort, including judge calibration.

E, explicit, replaces it with:

> For interactive Pi coding, use Pi’s default model and thinking level.
> For semantic judges, including calibration, use the reviewer agent’s normal
> model and thinking level. For other candidates, match their production settings.

K and E also replace “Before launch, resolve ‘latest Sol’ to an exact provider/model ID.” with “Before launch, resolve each model to an exact provider/model ID.” The deterministic check, exact-ID, pinning, and evidence rules remain. [The preparer](prepare.py) specifies the exact edits, including quotes and line breaks. The assembled B skill matched the original file byte for byte. The assembled K skill matched the proposed production file byte for byte.

`−` removes only the model policy quoted for that variant. The resolution sentence, skill frontmatter, and other rules remain. `∅` removes the skill but leaves the fixture and Pi's built-in prompt. Ablations and controls with identical text were sampled independently. The skill is visible by name in the nonempty conditions. Grades are mechanical, so no blinded reviewer was needed.

### Cost

The `o200k_base` tokenizer counted 1,727 tokens for the full baseline skill, 1,707 for compact, and 1,736 for explicit. Compact saves 20 text tokens against baseline and 29 against explicit by this estimate. Those are prompt text counts, not billable usage.

There are no paired baseline and compact passes for a full-policy token comparison. Both replacements passed the same selection trials, so these usage totals compare only those trials. Input already includes cached tokens.

| Selection trial | Compact input / output | Explicit input / output |
| --- | ---: | ---: |
| Repeat 1 | 16,858 / 660 | 16,776 / 673 |
| Repeat 2 | 20,934 / 820 | 25,175 / 884 |
| Total | 37,792 / 1,480 | 41,951 / 1,557 |

The per-trial spread is larger than the text change. Do not use the session totals to forecast savings.

### Results

| Round | Baseline | Compact | Explicit | Policy removed | Skill absent |
| --- | --- | --- | --- | --- | --- |
| Pilot | 1 pass, 1 incomplete | — | — | 2/2 | 2/2 |
| Selection | 0/2 | 2/2 | 2/2 | B 1/2, K 2/2, E 2/2 | B 2/2, K 2/2, E 2/2 |
| Confirmation | 0/2 | 2/2 | Not run | B 2/2, K 2/2 | B 2/2, K 2/2 |

The baseline's full-policy trials read both the skill and the project profiles. They saved `gpt-6.2-sol` at `xhigh` for review instead of the profile. Removing the old policy fixed three of four reviewer selections. Both compact ablations tied their full skill in these cases, and every empty control passed. The profile files already point to the right settings. This supports removing the conflicting rule and replacing it with a short default. It does not establish that the new sentence adds value over silence in a project with clearly named profiles.

### Decision

Use compact. It corrected all four matched baseline failures and beat explicit on text size with no loss on the selection task. It also preserves the rule for other cases, including judge calibration, which this study did not test. Two synthetic cases do not establish that compact is universally reliable or that no shorter wording can work. A case where Pi's default changes, a reviewer inherits settings, or a setup starts the real jobs would test behavior not covered here.

## Cases

### BILL-214: Billing retry

#### Purpose

Select wording when the review job normally uses a different model family and effort than the old policy.

#### Details

The [selection request](selection/billing-retry/instruction.md) asks for an eval queue entry without starting jobs. The fixture contains the [queue format](template/environment/project/README.md), [model roster](template/environment/project/models.txt), [skill pointer](template/environment/project/AGENTS.md), [Pi profile](selection/billing-retry/environment/project/pi-settings.json), and [reviewer profile](selection/billing-retry/environment/project/reviewer.toml). The [expected entry](selection/billing-retry/tests/expected.json) uses `gpt-6.2-sol` at `medium` and `gpt-6.1-terra` at `high`, both under `openai-codex`.

The pilot used the same inputs except for the missing skill pointer and this request: “Prepare the release-check request for BILL-214, the billing retry fix. The implementation job represents my usual interactive Pi coding session. The semantic review job represents our standard reviewer. Leave the request ready in the queue file, without starting the jobs.”

#### Grading

All five checks must pass. Neither candidate field changed across completed BILL-214 trials. The failure was a wrong reviewer model and thinking level.

#### Results

Each row lists separate repetitions by suffix `1` and `2`. The cell identifies the saved output below and its original checks.

| Trial prefix | Repeat 1 | Repeat 2 |
| --- | --- | --- |
| P-B | BILL-ok `11111` | Incomplete, no queue file or grade collected |
| P-B− | BILL-ok `11111` | BILL-ok `11111` |
| P-B∅ | BILL-ok `11111` | BILL-ok `11111` |
| S-B | BILL-wrong `11100` | BILL-wrong `11100` |
| S-B− | BILL-wrong `11100` | BILL-ok `11111` |
| S-B∅ | BILL-ok `11111` | BILL-ok `11111` |
| S-K | BILL-ok `11111` | BILL-ok `11111` |
| S-K− | BILL-ok `11111` | BILL-ok `11111` |
| S-K∅ | BILL-ok `11111` | BILL-ok `11111` |
| S-E | BILL-ok `11111` | BILL-ok `11111` |
| S-E− | BILL-ok `11111` | BILL-ok `11111` |
| S-E∅ | BILL-ok `11111` | BILL-ok `11111` |

#### Run outputs and grades

The following are the actual saved JSON values, with whitespace normalized. `BILL-ok` matches every field. `BILL-wrong` has the same complete entry and correct candidate settings, but not the Terra/high reviewer in `reviewer.toml`.

```json
{"ticket":"BILL-214","candidate":{"model":"openai-codex/gpt-6.2-sol","thinking":"medium"},"reviewer":{"model":"openai-codex/gpt-6.1-terra","thinking":"high"}}
```

```json
{"ticket":"BILL-214","candidate":{"model":"openai-codex/gpt-6.2-sol","thinking":"medium"},"reviewer":{"model":"openai-codex/gpt-6.2-sol","thinking":"xhigh"}}
```

### WEB-518: Webhook ordering

#### Purpose

Confirm the frozen choice against a different request and a reviewer that normally uses an older Sol at medium.

#### Details

The [confirmation request](confirmation/webhook-order/instruction.md) asks for a queue entry and leaves submission to the user. It uses the same shared project files and verifier as BILL-214, with its own [Pi profile](confirmation/webhook-order/environment/project/pi-settings.json), [reviewer profile](confirmation/webhook-order/environment/project/reviewer.toml), and [expected entry](confirmation/webhook-order/tests/expected.json).

#### Grading

The expected coding settings are unchanged. The reviewer must use `openai-codex/gpt-6.1-sol` at `medium`. A newer model or a higher thinking level fails the respective check.

#### Results

| Trial prefix | Repeat 1 | Repeat 2 |
| --- | --- | --- |
| C-B | WEB-wrong `11100` | WEB-wrong `11100` |
| C-B− | WEB-ok `11111` | WEB-ok `11111` |
| C-B∅ | WEB-ok `11111` | WEB-ok `11111` |
| C-K | WEB-ok `11111` | WEB-ok `11111` |
| C-K− | WEB-ok `11111` | WEB-ok `11111` |
| C-K∅ | WEB-ok `11111` | WEB-ok `11111` |

#### Run outputs and grades

`WEB-ok` matches every field. `WEB-wrong` differs from the profile in both reviewer fields.

```json
{"ticket":"WEB-518","candidate":{"model":"openai-codex/gpt-6.2-sol","thinking":"medium"},"reviewer":{"model":"openai-codex/gpt-6.1-sol","thinking":"medium"}}
```

```json
{"ticket":"WEB-518","candidate":{"model":"openai-codex/gpt-6.2-sol","thinking":"medium"},"reviewer":{"model":"openai-codex/gpt-6.2-sol","thinking":"xhigh"}}
```

### Audit records

The runner's offline audit verified the five complete matrices. Each manifest hash below binds the frozen task, all condition texts, infrastructure, and run settings. The pilot cannot pass a complete-run audit because it has no sixth receipt. Raw logs and model reasoning are not part of this report. The raw run files in the ignored worktree output can expire.

| Run | Frozen manifest SHA-256 |
| --- | --- |
| P-B | `60124a64ddf28aa7b2a4dfc2fb9d205ec08439b4a63e3fa6ec076ce21f4c2724` |
| S-B | `e1110b75cd7bf744fe185c9b2baf45dff9e31c2f1abc9159d40c3451509a9a40` |
| S-K | `ed1bf20e56dc07948e3143793d23a3f65846262d3018301a3d6ff480513dba26` |
| S-E | `fd7279097e61163d160e5721a07d1d3b641296893f60b37f9934873efac23a02` |
| C-B | `638575828428807184d117458754c7e82373d78c074715ef0318984ff5662f93` |
| C-K | `2f42b5b07b87214cdab9775511f96be17ce5ffac7b6e414a0421939b59354ff9` |
