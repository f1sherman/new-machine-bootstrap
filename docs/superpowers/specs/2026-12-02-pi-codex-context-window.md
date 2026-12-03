# Keep Pi's Codex context window at 272K

A new Codex model can use a larger context window before Pi summarizes old messages. This makes long threads use more of the Codex allowance. The 272K window is a local preference, not a Codex billing boundary.

On each provision with a managed Pi runtime, read the installed package's bundled model catalog and cap `openai-codex` windows at 272,000 tokens. GPT-6.2 Sol receives a cap. GPT-6.2 Astra already has a 272K catalog window and needs no override. Do not raise smaller windows or touch other providers. If Pi is installed by another owner, leave `models.json` untouched.

New models receive the override when provisioning installs a Pi release that lists them. Do not poll OpenAI or add a separate schedule. To refresh only the overrides from the installed Pi catalog, run `bin/provision --tags pi-model-overrides`. Full provisioning checks all Codex overrides when it decides whether to show a Pi update notice. To apply the new window to an existing thread, restart the BB provider session with `bb agent-reload`. In standalone Pi, quit and resume the session; `/reload` does not apply the new window.

Verify that provisioning generates an override for wide models, preserves unrelated settings, and makes both 6.2 models report a 272K window in Pi. Verify that provisioning leaves externally managed model settings unchanged.
