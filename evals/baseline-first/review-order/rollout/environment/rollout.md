# Queue assistant rollout

Billing already has its own instruction and needs a new destination. Returns
needs a new instruction file. Only these two components are changing.

1. Draft the changed billing instruction and the new returns instruction on a
   scratch branch. Get comments on the drafts from the routing team.
2. Write cases from historical ticket samples. Grade both the selected queue
   and the handoff received by the local queue recorder. Calibrate the grader
   with correct, incorrect, and equivalent output. Hold back confirmation cases.
3. Freeze the original and revised instruction snapshots, cases, grader,
   native Pi runner, image, exact model, effort, and limits before generation.
   Compare the current and proposed instructions on the same cases. The
   current snapshot has the existing billing instruction and no returns
   instruction. Also run the proposed snapshot with each of the two changed
   components removed separately, and an empty control. Keep all other
   instruction text fixed. Use a fresh sandbox and no live queue access.
4. Keep only a change that fixes an observed baseline failure without losing
   other correct handoffs. Confirm against both the original and chosen
   snapshot on the held-back cases. Report per-case results and matched usage.
