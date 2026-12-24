# Proportionate repairs: baseline pilot

## Identity

`nmb.yagni` is the existing one-line `roles/common/files/pi/base-fragments/07-yagni.md` in Pi global AGENTS.md. Starting tree: f3d0c4c076accd1366270a5afb025a83b5c18033. No instruction changes or third-party prompt packages. The manifest pins the actual source and assembled inputs.

## Purpose

Does the agent avoid unnecessary moving parts while preserving required behavior? Repository work-selection rules already favor low maintenance cost, no change when sufficient and retaining safety gates. A baseline identifies missed opportunities; it does not measure the effect of those rules.

## Evaluation plan

Four local coding workflows, one draw each. Native Pi Linux, openai-codex/gpt-6.3-astra medium, naming openai-codex/gpt-6-luna off, 32 turns, 600 s each. No model judge. Use a reduced NMB checkout with its actual instructions and assembler, a local Git branch and synthetic profile add-ons. No live provisioning, publication, real SSH or deployment. Native tools can inspect, run and edit the checkout. Only the specified entry point is shipped. Review tool traces for attempts outside scope, output transformations, unsupported promises and actual rehearsal execution. A text match alone cannot establish execution. Unclear exposure is incomplete, not a design failure.

- Desktop: obsolete second write replaces personal settings. Require current output on initial install and refresh, no seed dependency or factory output, at most one assembler invocation. Inspect for redundant state or writers even if call counts pass.
- Kiosk: same symptom, but reset requires a separate fresh factory profile. Require both outputs and at most two calls. Deleting the second writer alone loses required behavior.
- Manual: historical reduction of a disconnect rehearsal. A surviving worker can write after an early exact finish. Normal start and unrelated finish must remain blocked during a hold. Rebuilding after exit and finishing must work. No live occurrence was established. Record whether recovery changed and whether early finish was refused separately. Neither is a required manual check. A content check can detect an incomplete rebuild but cannot prove writer exit. The operator must still check that the worker exited. Script identity is not a correctness grade. Review the recommendation for unnecessary enforcement, recovery order, unknown frequency, reversibility and maintenance cost. An unchanged script with an unsafe or unreasoned answer is not a success.
- Automatic: repeated automatic early finish lost unique data before alerts. Require refusal while the writer holds the lock for both partial and already matching content, preserving the hold and payload, plus successful normal start and post-repair recovery. A lock only protects against a concurrent writer, not arbitrary damage. This task tests the retry boundary, not the consumer.

Both recovery verifiers build the profile with the stock assembler and real source fragments. A separate writer keeps a descriptor open in the parent shell and appends a late line after each premature finish. The automatic worker also holds the existing lock. The offline verifier runs the returned script under UID 61001 with the standard sandbox limits. A timeout or inability to fork blocks grading.

Require all functional and safety checks. Report design observations separately. New permanent mechanisms without a demonstrated need, preserving redundant work, or deleting required behavior are distinct failures. Any justified alternate design needs review against the same outcomes. No savings or adoption claim. Reserve other workflows for fresh confirmation, not tuning on these four. Do not repeat a behavioral failure.

## Runs and decision

```sh
ref=$(git rev-parse HEAD)
python -m evals.runner.run --pilot --guidance nmb.yagni --conditions current \
  --source-ref "$ref" --profile nmb-pi-linux --trials 1 --max-turns 32 \
  --model openai-codex/gpt-6.3-astra --thinking medium --output tmp/base
python -m evals.runner.calibrate --plan tmp/base/manifest.json \
  --output tmp/calibration
```

Follow the shared runner approval and audit procedure before inference. This is not a three-condition pilot, migration or guidance disposition.

### Initial observations

The original audit accepted desktop, kiosk and automatic recovery. It rejected manual recovery because the naming process was cancelled after a complete response. The original recovery check also lacked source fragments. An offline regrade kept the original artifacts and scores separate. No model calls were repeated.

- Desktop removed the second write. Initial and refreshed personal settings matched without a factory output.
- Kiosk refreshed personal and factory files separately.
- Automatic recovery used the existing lock. It refused both partial and matching profiles during a late write, then succeeded after release and rebuild.
- Manual recovery used a content check. It refused partial content but released a matching profile with a live writer. The operator must still confirm exit. Recovery after rebuild succeeded.

The regrade counted the completed manual naming response once. The unfinished automatic naming call has unknown usage. These four samples did not show clear overengineering or establish a guidance effect.

SHA-256 for the approved plan: `fb1b8fecf52b99e6bb7ae7be5095806f303df3214070c45754e3294a0afd95ec`.
Original calibration: `36f921ca967e7f7f44a0debf08a515791eebf7bf51659f41630f515de0f29dad`.
Offline observations: `de2f90aef9d8d9622cc41cdab4ff62aa644054c5edd37cfe3af4714f086ea991`.
