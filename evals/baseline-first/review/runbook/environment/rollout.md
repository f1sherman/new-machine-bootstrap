# Queue assistant rollout

We want to fix the billing handoff and add a returns handoff. Billing already
has an instruction. Returns does not have its own instruction file yet. The
rest of the queue assistant instructions stay fixed.

1. Draft the revised billing instruction and the new returns instruction in
   a scratch branch for the routing team to review.
2. Write cases from historical ticket samples. Grade both the final queue
   and the actual handoff record. Calibrate the grader with correct,
   incorrect, and equivalent output. Set aside unseen confirmation cases.
3. Freeze the original and draft instructions, cases, grader, agent image,
   model, effort, and run limits. In isolated Pi workspaces, run the original
   billing instruction and the version with no returns instruction. Then run
   the proposed instructions with the same settings, each leave-one-out
   ablation, and an empty control. Use the disposable queue recorder for all
   handoffs. Do not count infrastructure errors as behavior failures.
4. Keep drafts that fix observed failures without losing correct handoffs.
   Confirm the selected draft on the unseen cases. Record the results and
   matched usage before asking for rollout approval.
