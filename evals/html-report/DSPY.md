# Offline DSPy replay

DSPy can rank these report instructions from results that the existing native
runner produced. It does not replace Pi, Harbor, or the report verifier. For
this small study, sorting the same pass counts directly gives the same result
with fewer dependencies.

## What ran

[DSPy 3.5.0](https://pypi.org/project/dspy/3.5.0/) ran in a disposable non-root
Docker container with no network, credentials, or tracing. The dependency
was installed only in its test image. The input was a dedicated local folder
holding the 20 saved development deliverables, the two synthetic development
cases, the approved shell, and the actual artifact checker. The container did
not get confirmation cases, scores, raw sessions, or other study data.

A `dspy.Module` looked up each recorded condition, case, and repeat. It ran
`verify.grade` on the saved files and asserted that every check agreed with
the saved Harbor results. [`dspy.Evaluate`](https://github.com/stanfordnlp/dspy/blob/main/dspy/evaluate/evaluate.py)
used the per-run rule that all required checks must pass. An unknown
candidate failed the lookup instead of returning a guessed score or starting
a new run.

| Recorded development condition | Passes |
| --- | ---: |
| Deployed prior | 0/4 |
| First revision | 3/4 |
| First revision minus the completion paragraph | 1/4 |
| Empty skill | 0/4 |
| Final revision | 4/4 |

This was a saved-artifact replay: zero model calls, zero new native trials,
and no prompt optimization. It had no role in finalist selection or
confirmation. The run receipt SHA-256 is
`bd9b199666cb9ac0151920b8b46f25825b3124bdc90b0b771f2dcc4e111264ee`.

## If a live spike is needed

Keep the adapter outside production. It should freeze a proposed instruction,
then dispatch only approved starts to the shared runner and read its audited
artifact-verifier results. A new instruction has no offline score. DSPy's
[proposal optimizers](https://github.com/stanfordnlp/dspy/blob/main/docs/docs/learn/optimization/optimizers.md)
require generation and evaluation calls; do not allow them to start trials on
a cache miss. The smallest useful new experiment is one fixed proposal and
four fresh development starts: one run per condition on each of two cases,
matched against the unchanged baseline. Cap them at the same 18 turns and
300 seconds with no paid judge. If DSPy is to generate the proposal instead
of taking it as input, authorize at most one proposal model call separately,
with an exact model, effort and output cap. This could check the adapter on
new wording; it would not establish an optimization gain.
