# Guidance editing order

Does the unchanged `eval-design` skill lead an agent to observe the intended failure before it drafts the guidance that would fix it? Closed PR #858's four execution runs passed using deterministic ticket replay. Its plan reviews do not answer this question.

Two new representative tasks use a real nested Pi call to grade classifier outputs without scoring the policy's wording. The cracked-spine case updates an existing desk instruction and a checked-in case. The midnight-leak case adds the text of a previously empty component and a new case. Task prompts ask for checks and the change without specifying their order. Both preserve a separate, unchanged case. They use disposable fixtures, not a production classifier or live service. Inner calls test simple output-only classification, not an end-to-end product. Outer calls perform the complete local editing and check workflow. Fixed context uses the [prompt-evaluation fragment from the original study](08-prompt-evaluation.md) and normal native Pi discovery, not Brian's entire deployed stack. No semantic judge, publication, or provision.

Frozen decision rule: run two independent trials per case under the unchanged checked-in skill. If all complete cases pass the order check, stop and leave the skill unchanged. An incomplete, passing baseline classifier call, or unrelated task failure does not demonstrate premature drafting. Go forward only if an agent completes the task but drafts or edits the target before observing its intended failure. In that event, test one minimal rule against both tasks, two repetitions, with the original skill reconstructed by removing only the rule, and with the selected skill empty. Require every revised trial to complete and follow the order, with a matched failure on that case under unchanged guidance, and no revised regression. Treat inconsistent ordering within the implicated cells as uncertain, not a basis to merge.

The grader checks an actual old-policy result in the native stdout tool record: the changed case has the new expected label, the original label is returned, and the preservation case still passes. It checks that the same cases pass after a real policy change while keeping fixed instructions unchanged. It also checks the first observable edit of the guidance against the result order. Review the whole visible tool and response record for earlier prose drafts, shell writes, or edits the verifier cannot recognize. Private reasoning is not evidence of a draft. Malformed nested output and provider errors are incomplete, not the expected failure. Do not draw a replacement after a behavioral failure. Compare only matched full passes. The runner reports outer usage; nested calls report their own usage separately.

Pinned outer and inner model: `openai-codex/gpt-6.2-sol`, `medium`. Outer budget: 24 turns, 420 seconds. Inner call: 65 seconds, no tools, extensions, skills, context files, MCP, templates, or persistent session. The child process reuses the shared runner's bounded inference credential and egress. It does not open another network route.

## Reproduce the comparison

Use the [shared runner setup](../runner/README.md#install). The study assembles the exact tested skill from `revised/`. Removing the selected fragment reconstructs the original skill. To check the assembled text against the current source before a fresh comparison:

```sh
f=roles/common/files/config/skills/common/eval-design/SKILL.md
bin/assemble-guidance --check evals/guidance-order/revised "$f"
```

Run the offline calibration first, then the full matched comparison. Use new output directories for each run.

```sh
f=evals/guidance-order/study.toml
v=tmp/harbor-venv/bin/python
"$v" -m evals.runner.calibrate --study "$f" --output tmp/order-cal
"$v" -m evals.runner.run --study "$f" \
  --model openai-codex/gpt-6.2-sol --thinking medium \
  --trials 2 --max-turns 24 --output tmp/order-live --live
"$v" -m evals.runner.run --audit tmp/order-live
```

Use `--conditions without` to run only the original skill. See the [results](RESULTS.md) for the frozen conditions, regrade, and observed behavior.
