# pstack harness adapter

## Authority

Use pstack as task guidance within the current user request and local policies. Existing repository, safety, test-value, worktree, provisioning, commit, PR, and publication rules remain authoritative. The upstream autonomy defaults do not grant new authority. In particular, a workflow name does not authorize a merge, external message, deployment, deletion, credential action, or third-party contribution.

Keep native execution for ordinary implementation steps. For a user-invoked pstack workflow, use its required delegates through the installed interface when the current request and session policy permit delegation. For `how`, a narrow question needs one read-only explainer; do not replace that explainer with the parent's own answer. If delegation is not permitted or available, report that specific limitation. Do not rewrite managed skills as an automatic side effect of a broken workflow.

## References

The upstream root is `$HOME/.local/share/new-machine-bootstrap/pstack`. Resolve root-qualified paths such as `skills/how/SKILL.md` from this root. Resolve relative links from the file containing them. In particular, poteto-mode's `playbooks/<name>.md` means `$HOME/.local/share/new-machine-bootstrap/pstack/skills/poteto-mode/playbooks/<name>.md`, not a top-level `playbooks/` directory. The entry directory is not the upstream root. Files in `agents/` are prompt references, not registered agent types.

For `/name` or a bold skill reference, read `skills/<name>/SKILL.md`. For `poteto-agent` or `comment-sicko`, read `agents/<name>.md` as part of the brief for an authorized existing agent. Include this adapter and the absolute upstream poteto-mode path in that brief. Do not install agent types or packages mid-task.

## Tools and models

Use only tools present in this session and their exact schemas.

### Model setup

For `setup-pstack`, read [MODEL-SETUP.md](MODEL-SETUP.md) and use its native discovery, budget, recommendation, confirmation and save procedure instead of upstream Cursor rule-writing. Choices are machine-local and harness-specific; no model IDs or catalogs are installed in the skills.

### Model dispatch

In Claude Code, run `ruby <adapter-directory>/models.rb show claude-code` to read the machine-local profile. A failed read blocks model selection rather than resetting it. Codex uses inheritance; persistent setup is not supported there. Pi does not provision these entry points.

Precedence is an explicit user model choice, then the saved role selection, then `inherit-parent` for an unconfigured or omitted role. This overrides all upstream Cursor model defaults, including repeated defaults in routed skills. Never import a catalog or profile from another machine or harness.

Before each Claude Code delegate launch, check the native Agent/Task schema and currently available model choices. Run `ruby <adapter-directory>/models.rb resolve claude-code <exact-role> <catalog-file>` using fresh evidence in the shape defined in MODEL-SETUP.md. A configured but unavailable model blocks that role and requires setup. An explicit override can replace it after validation, without changing the saved profile.

Pass the accepted native model value. For `inherit-parent` or `auto`, omit the override and choose a native agent profile that inherits. For a configured model, override any agent-pinned model. Panel size and judge selection follow upstream guidance within the current orchestration limits. The parent chat model stays unchanged.

The local setup guide owns profile schema, budget handling and confirmation. Do not rerun setup or change saved choices merely because a normal task encounters a stale model.

Separate agents provide separate contexts, not model diversity. When a panel uses the same model, state that fact and never claim multi-model consensus. If the user explicitly requires distinct models, discover available choices and report a blocker only if that requirement cannot be met.

| Upstream concept | Native mapping |
| --- | --- |
| Read, Grep, Glob, Bash | Current file-read, search, find, and command tools. |
| Task | Installed delegation interface, only within its authorization and orchestration rules. Never pass Cursor fields to it. |
| AskQuestion | Current question mechanism, or a plain question only when local policy requires user input. |
| TodoWrite | Installed checklist mechanism; otherwise a task-local plan. |
| Cursor model slug | Use the validated local role mapping above. Resolve explicit user overrides through fresh model discovery; never forward an upstream slug blindly. |
| Readonly worker | Use a read-only agent contract when available. The brief forbids edits; inspect actual changes before accepting results. |
| Cloud agent, resume, background execution | Use the current harness contract, including its isolation, reuse, notification, and durable-work rules. |

For Claude Code, map read-only roles to the built-in `Explore` agent and poteto-agent/comment-sicko responsibilities to the built-in `general-purpose` agent with the upstream brief. Use the current native Agent/Task schema. Pass the resolved model for a configured role. For an inheritance alias, omit the model and verify that the chosen profile inherits: a custom agent can pin a different model even when the call omits `model`. The plugin-specific `pstack:poteto-agent` and `pstack:comment-sicko` agent types are not installed.

Claude Code can also read upstream `docs/harness/claude-code.md` for other tool mapping, but this adapter and current tool schemas take precedence. Codex uses its current native tools and authorized subagent API.

## Unsupported capabilities

This integration does not install `cursor-team-kit`, Cursor automations, cloud agents, Bugbot, or external MCP servers. `setup-pstack` configures only the machine-local native profiles described in MODEL-SETUP.md; it does not write `.cursor` rules or change global instructions. Discover existing authorized tools before using an integration. Access to tools does not authorize searching unrelated private history.

Use existing browser/terminal verification and PR workflows when they meet the upstream step's purpose. Name the substitution. If a required dependency, independent review, live surface, or evidence source is missing, stop that workflow and report the exact missing capability. Optional unavailable steps can be skipped with a reason. Never treat a skipped verification step as a pass.

Bundled scripts are reference material, not installation hooks. Inspect a script and its dependencies before execution; respect the task's authority and repository boundary. Use the existing PR workflow rather than upstream shipping scripts. No background process, watcher, loop, or schedule is authorized merely by loading pstack.

## Scope

Activation lasts for the explicit task. Later unrelated requests return to the default workflow. Report only outcomes supported by actual execution evidence.
