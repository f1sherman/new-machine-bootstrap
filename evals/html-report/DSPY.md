# Offline DSPy replay

DSPy can rank these report instructions from results that the existing native
runner produced. It does not replace Pi, Harbor, or the report verifier. For
this small study, sorting the same pass counts directly gives the same result
with fewer dependencies.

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
