# Keep Pi's Codex context window at 272K

A new Codex model can use a larger context window before Pi summarizes old messages. This makes long threads use more of the Codex allowance. The 272K window is a local preference, not a Codex billing boundary.

Keep the existing explicit overrides and add GPT-6.2 Astra and Sol. On each provision with a managed Pi runtime, read the installed package's bundled model catalog and add a 272,000-token override for each `openai-codex` model with a larger window. Do not add overrides for smaller catalog windows or touch other providers. If a model already has an override, do not leave it above the catalog window. Keep the explicit overrides available on hosts that manage Pi separately. Preserve unrelated entries in `models.json`.

New models receive the override when provisioning installs a Pi release that lists them. Do not poll OpenAI or add a separate schedule. To refresh only the overrides from the installed Pi catalog, run `bin/provision --tags pi-model-overrides`. Full provisioning checks all Codex overrides when it decides whether to show a Pi update notice. To apply the new window to an existing thread, restart the BB provider session with `bb agent-reload`. In standalone Pi, quit and resume the session; `/reload` does not apply the new window.

Verify that provisioning generates an override for a wide model not in the explicit list, preserves unrelated settings, and makes both 6.2 models report a 272K window in Pi.
