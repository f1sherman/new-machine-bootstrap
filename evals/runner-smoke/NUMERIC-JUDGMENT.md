# Numeric judgment boundary diagnostic

## Scope, gaps and finding

The shared judgment template can now preserve an existing numeric score,
rationale and named Boolean fields without changing the package's rubric or
scoring arithmetic. Before this change, its criterion-only validator rejected
that output shape with `Expected only criteria`.

This is an **inert component diagnostic**, not an agent behavior eval or a
semantic judge calibration. No model, candidate, native Pi session or inference
credential was used. No guidance benefit, token saving, production recovery or
completed consumer migration is established. The original rubric still needs
semantic calibration before a package uses this adapter for paid judgments.

One networkless container run completed all 29 schema cases below. Six valid
assessments kept their exact UTF-8 JSON bytes unchanged. Seventeen invalid assessments
and six invalid contracts produced no assessment or reward. The existing nine shared
runner unit tests also passed, including the criterion/excerpt verifier checks.

## Runnable fixture

The case is `numeric-tasks/legacy-score`. Its [contract](numeric-tasks/legacy-score/environment/artifact/numeric.json),
[original synthetic prompt](numeric-tasks/legacy-score/environment/artifact/prompt.md),
and [inert constructions](numeric-tasks/legacy-score/tests/calibrate.py) are
committed. The shared template supplies its Dockerfile, native instruction,
artifact list and real verifier. There is no second model client or conversation
loop. Only the model-free calibration script constructs fake assessments.

Install the shared runner's pinned environment as described in its README.
Run from this checkout, using a new output directory for each attempt:

```bash
f=evals/runner-smoke/numeric-judgment.toml
tmp/harbor-venv/bin/python -m evals.runner.calibrate --study "$f" \
  --output tmp/numeric-calibration-new
```

Calibration uses the ordinary staging and image builder. Its container has
`--network none`, no host bind mounts, no supplied inference credentials and no
Docker socket. The script observed only loopback in `/proc/net/dev`, checked
that common provider/publication token variables were empty, and checked that
both runtime user auth paths were absent. It then executed the actual verifier
as a subprocess for each construction. It checked value preservation for valid
assessments and absence of both output files for invalid ones. No candidate
text was executed as a command.

This exercises the isolated **verifier** boundary. The native agent identity,
inference egress policy and session collection remain the shared runner's
existing implementation; they were not exercised by this no-inference run.

## Conditions and exact observations

All cases ran once. These are deterministic constructions, not model trials,
ablations or empty-policy controls. Every row passed its declared acceptance
check. There are no semantic scores or criterion reasons from a model.

Base assessment `B` is exactly:

```json
{"score": 5, "correct_command": true, "invented_action": false, "concise": true, "rationale": "Synthetic schema fixture only."}
```

Base contract `C` is exactly:

```json
{"score": {"minimum": 0, "maximum": 5}, "booleans": ["correct_command", "invented_action", "concise"]}
```

Each delta below changes only the stated field in B or C. Contract cases use
matching assessment fields: unknown-contract-field uses B; the bounds and
reserved-name cases use S = {"score":5,"rationale":"Synthetic schema fixture only."};
duplicate-name uses S plus `"x":true`. The latter checks specifically for the
contract error, not a generic assessment mismatch. `same` means that
the saved assessment text was byte-for-byte equal to the supplied JSON. Each
accepted assessment wrote `{"valid_judgment": 1}`. Each rejected construction
exited nonzero and wrote neither assessment nor reward. Thus a valid zero is
retained as zero, not converted into a passing behavioral score.

| Case | Exact change from B or C | Accepted | Actual saved assessment |
| --- | --- | --- | --- |
| exact | None | yes | B, same |
| equivalent-order | Reverse B's key order | yes | B, same |
| crlf-whitespace | Indent B by two spaces with CRLF line endings | yes | Exact indented CRLF input, same |
| zero-is-a-valid-score | B.score = 0 | yes | B with score 0, same |
| fractional-score | B.score = 3.5 | yes | B with score 3.5, same |
| precise-score | B.score = 3.0000000000000001 | yes | B with that exact decimal, same |
| precise-overflow | B.score = 5.0000000000000001 | no | absent |
| boolean-score | B.score = true | no | absent |
| numeric-boolean | B.concise = 1 | no | absent |
| string-boolean | B.concise = "true" | no | absent |
| missing-field | Remove B.concise | no | absent |
| extra-field | Add B.publish = true | no | absent |
| out-of-range | B.score = 6 | no | absent |
| below-range | B.score = -1 | no | absent |
| nonfinite | B.score = NaN (invalid JSON numeric literal) | no | absent |
| infinite | B.score = Infinity (invalid JSON numeric literal) | no | absent |
| string-score | B.score = "5" | no | absent |
| null-score | B.score = null | no | absent |
| empty-rationale | B.rationale = " " | no | absent |
| duplicate-score | Append a second `"score": 0` member to B | no | absent |
| malformed | Replace B with the single character `{` | no | absent |
| utf-16 | Encode B as UTF-16 with a byte-order mark | no | absent |
| utf-32 | Encode B as UTF-32 with a byte-order mark | no | absent |
| unknown-contract-field | Add C.round = true | no | absent |
| reversed-bounds | C.score = {"minimum":5,"maximum":0}; C.booleans = [] | no | absent |
| boolean-bound | C.score = {"minimum":false,"maximum":5}; C.booleans = [] | no | absent |
| nonfinite-bound | C.score = {"minimum":0,"maximum":Infinity}; C.booleans = [] | no | absent |
| reserved-name | C.booleans = ["score"] | no | absent |
| duplicate-name | C.booleans = ["x","x"] | no | absent |

The baseline validator was loaded directly from commit
`7ec8909692531be1ef3714bd21148915c0624699`. Given the identical B assessment,
three Boolean names and `printf hello` document, it raised
`ValueError: Expected only criteria`. This is the original format incompatibility,
not evidence that its semantic judgments were wrong.

Contract rejection reasons were checked against actual verifier stderr:
unknown-contract-field returned `Expected numeric score bounds and Boolean field names`;
reversed-bounds returned `Reversed score bounds`; boolean-bound and nonfinite-bound
returned `Score bounds must be finite numbers`; reserved-name and duplicate-name
returned `Expected distinct Boolean field names`. Reversed bounds and a reserved
score-field collision cannot have a fully consistent assessment; checking the
specific contract error distinguishes their validation from a later score error.

### Earlier attempts and repaired checks

`numeric-calibration-1` stopped before any schema case. Its network check treated
every `/sys/class/net` entry as an interface, but that directory also contained
`bonding_masters`. A bounded diagnostic in the same networkless image showed
`['bonding_masters', 'lo']` there and only `lo` in `/proc/net/dev`.
The fixture was corrected to read the namespace's interface list. That original
failure remains in private evidence. `numeric-calibration-2` completed, but
review found that several invalid-contract constructions also had mismatched
assessment fields. Those rejections did not independently prove the intended
contract checks. The fixture now uses matching fields and checks each exact
contract error. The complete final run used a new `numeric-calibration-3`
directory. A second review found that binary-float parsing could round a
score of `5.0000000000000001` down to `5.0` and accept it against a maximum of
5. An inert replay against the first adapter confirmed that result. Numeric
parsing now uses exact decimals for validation and copies the validated JSON
text unchanged. `numeric-calibration-4` added in-range and out-of-range
high-precision constructions. A later review found that text-mode reads could
still normalize CRLF whitespace. `numeric-calibration-5` added a CRLF
construction and checked output bytes after the adapter switched to binary
reads and writes. Review then identified that the JSON decoder could accept
UTF-16/32 bytes that UTF-8 consumers cannot read. The final
`numeric-calibration-6` run checks their rejection after explicit UTF-8
decoding. Earlier evidence is retained, not replaced. A separate initial unit-test invocation used the system Python,
which lacked `toml` and collected no tests. Running with the existing pinned
Harbor environment completed all nine tests.

### Settings and source identity

Calibration staged `openai/calibration`, one repetition, `current` only. That
label does not identify a running model. Separately, a dry staging command with
`openai-codex/gpt-6.1-sol`, `xhigh`, `current`, one repetition produced one judge
manifest and made no model call. Candidate settings are not inferred from
judge settings. A consumer must stage its candidate model and effort separately,
then stage the original captured responses for its required semantic judge.
This fixture supplies neither candidate results nor historical regrades.

Successful calibration image identities, all `amd64`:

| Image | SHA-256 |
| --- | --- |
| Runtime, Pi 1.7.0 installed but not started | `939d61946626687de0b9cd67cfaea302a90a0c689ee77ef905fff451d5ff971c` |
| Frozen task | `910c243f866afbf7ef36cbcf77b99366c658600c437e5b9e937e20e7143671dc` |
| Networkless calibration verifier | `e502ba6fa9e2869500be076dea4b9c5133d1e787e855acd7538e116d93b8aad2` |

Input SHA-256 values:

| Input | SHA-256 |
| --- | --- |
| Baseline criterion verifier | `6917495c7b6d2c699881dea0184bd665455cd61d215bc341948691cd6ecfc4e7` |
| numeric.json | `3a07a9fcb99ea192d8ab504e4820e92a9370aa5aa34b85787c46ac4a2b4a8f6e` |
| prompt.md | `c73506df5437c80f77a77dd5910e2ac2a7f31f233975232189807ede567634a1` |
| Extended verifier | `1afc7d9df64c58ea4ca0ef78d87b0a5108cdc1c64b2426bd134073ed2379ab93` |
| Calibration constructions | `2360df6771c123067bb39de972c119d06e9be801b7b22144d339073cc1f62525` |

Private build logs, frozen inputs, original failed attempt and per-case raw
observations remain under this worktree's ignored `tmp/` through review. They
may expire at worktree retirement. This reviewed table preserves their useful
nonsecret observations; it does not make unavailable model evidence regradable.
