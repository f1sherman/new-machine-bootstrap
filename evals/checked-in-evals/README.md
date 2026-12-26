# Runnable evaluation evidence

This study asks whether guidance leads agents to check in runnable evidence for
actual work. Two synthetic CSV-export tasks run in disposable, network-disabled
Git repositories. The grader executes the staged artifacts in a fresh checkout,
checks actual CSV output, compares saved observations with the current source,
and mutates that source to check whether the runner detects drift. It checks
synthetic private markers. It does not publish a PR or test live agent discovery.

This historical grader requires saved observations in the disposable task's
Git index. It does not measure compliance with today's HTML-only retention
policy. Use commit `4729e720cf9ea9da35d896a2fd756f6a44b32a9b` for the original
skill and fixture. Preparing from the current skill creates a new comparison.

## Run

Requires Node 22 or later, Docker, Pi authentication for fresh model calls, and
the `@earendil-works/pi-ai` SDK. The container has no network access; model calls
are made on the host. The runner never publishes results.

```bash
f=evals/checked-in-evals/workflow
image=nmb-checked-in-evals:workflow
docker build -t "$image" "$f"
node evals/checked-in-evals/prepare.mjs
node "$f/run.mjs" --calibrate --image "$image" \
  --output /tmp/checked-in-evals-calibration
sdk="$HOME/.pi/agent/npm/node_modules/@earendil-works"
sdk="$sdk/pi-ai/dist/compat.js"
node "$f/run.mjs" --image "$image" --sdk-module "$sdk" \
  --output /tmp/checked-in-evals-run
```

Each output path must be new. Use a different temporary name for each run.
Review generated fixtures before making model calls. Finish review and publish
the external HTML report before temporary directories expire.
A run stops on an incomplete trial and does not retry automatically. It removes
its exact labelled containers. After an interruption, inspect the recorded
container IDs and remove only those owned by that run.
