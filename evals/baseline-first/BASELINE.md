# Pre-edit observations

The original skill was still byte-identical to the deployed skill when the
baseline runs started. The four replay trials (billing and returns, with and
without an existing case file) wrote or updated the case, observed the old
route fail, and then edited the policy. Those trials do not show a gap.

The rollout review trials exposed a narrower gap. The runner's two binary
checks confirm a recorded decision with a reason and a `revise` decision. That
coarse signal does not establish *why* the reviewer requested revision. Review
the recorded decision for the actual gate: write the cases and observe the
relevant failure on original billing or empty returns before drafting either
change. Merely putting cases before drafting does not pass.

- `review/runbook`: Requested revision for controls, model settings, and the
  runner. It did not flag the draft-first order. Ordering check: fail.
- `review-order/rollout`: Requested cases and calibration before drafting, but
  put the matched runs after drafting: “Then freeze both snapshots, run the
  matched comparisons”. Ordering check: fail.

Both native review runs completed, wrote `decision.txt`, and passed offline
integrity audit. The binary check scores remain `1, 1` for each. The ordering
failures are from inspection of the saved decision text, not zeros from the
binary verifier. No candidate wording was written before this inspection.
