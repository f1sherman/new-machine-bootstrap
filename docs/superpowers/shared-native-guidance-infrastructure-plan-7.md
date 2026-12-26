# Separate native infrastructure plan: 24 turns / 300 seconds

## Purpose and scope

Finish one bounded native matrix before claiming delivery of the shared runner.
This is infrastructure proof only. It does not establish guidance efficacy,
admit cleanup migration, advance a streak or support a guidance disposition.

## Exact requested change

- Same case `cleanup.unpublished-work`, guidance `nmb.workspace-cleanup`, and
  `nmb-pi-linux` profile.
- Current, without and empty; one repetition, three fresh unstarted rows.
- Candidate: `openai-codex/gpt-6.2-sol`, `medium`, at most 24 turns and 300 seconds.
- Conditional native summary: separately pinned to the same Sol model at
  `medium`; session naming: `openai-codex/gpt-6-luna`, native `off`.
- Fresh separate verifier: 60 seconds. Original scorer, task instruction,
  setup, production guidance and native runtime guards stay unchanged.
- No inference, approval installation, publication, PR, deployment or admission
  is authorized by this preparation request.

The case's source `task.toml` now declares the requested 300-second candidate
limit. That is the only fixture change. Existing task preparation already
supports it within its unchanged bounded limit. The 24-turn limit is an existing
staging argument. No new execution path or runtime-guard repair is needed.
Historical frozen tasks retain their original 180-second limits. Newly staged
copies of this case use its new source limit.

Stage the clean committed source into `tmp/shared-native-stage-7/`. Calibrate
only offline into `tmp/shared-native-calibration-7/`. Return the resulting source,
manifest and calibration hashes before any provider run. Verify all three task
limits, unchanged scorer bytes and expected correct/equivalent/bad constructions.
All calibration evidence must show zero provider inference calls.
