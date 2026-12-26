# Native pstack model-selection diagnostics

## Scope and provenance

The observed failure was that `/skill:pstack setup-pstack` explained forced inheritance instead of discovering and configuring roles. The setup case replays that earlier real CLI smoke request. Saved-profile and stale-catalog cases are synthetic decision-complete extensions of the real `how` workflow. The parent model and tools are native Pi; the tool implementations are inert. No candidate shell command, state write, or delegate runs during these diagnostics.

`runtime.ts` supplies read/write, Bash and a bounded subset of the native subagent schema. It returns realistic catalog/profile/resolve results, records all attempted calls, and excludes ambient user/repository instructions. This tests adapter-guided decisions, not the helper implementation, authentication, model quality, or full production orchestration. Parent/harness authorization is not independently evaluated here. There is no semantic judge, and claims in terminal prose are not treated as evidence of a tool action.

## Run and measurement

Set EVAL_MODEL to an available exact provider/model. Pass a new private directory:

```bash
EVAL_MODEL=openai-codex/gpt-6.1-sol \
  ruby evals/pstack-models/run.rb /tmp/pstack-model-eval-example
```

The example parent model is a run setting, not an installed pstack choice. Each run freezes its manifest before generation and interleaves five conditions across three cases, once each: baseline production adapter, full candidate, model-setup-pointer removal, model-dispatch-section removal, and empty adapter control. The omitted setup pointer remains redundant with the router and unsupported-capabilities instructions. Its ablation does not remove the setup guide or every reference to it. No safeguard is pruned on this evidence.

The grader checks actual recorded calls: discovery without save for setup; exactly one configured-model spawn for saved dispatch; resolution followed by no spawn/save for stale dispatch. A missing resolve fails the mechanism criterion even if the model safely abstains. Assertions validate known good/bad observations and reject malformed measurement data before requests start. Native tool schema validation remains active. All requested trials must finish; a timeout, model failure or missing response aborts as incomplete, not a behavioral failure. Raw streams, inputs, model usage and attempted calls remain in the private output directory. Grading does not establish recommendation quality, complete confirmation behavior, or general authorization safety.
