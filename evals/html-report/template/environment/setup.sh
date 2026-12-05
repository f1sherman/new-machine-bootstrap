#!/bin/sh
set -eu
cd /workspace
chown root:root /workspace
git config --system --add safe.directory /workspace
export GIT_AUTHOR_DATE=2026-01-15T12:00:00Z GIT_COMMITTER_DATE=2026-01-15T12:00:00Z
git init -qb main
git config user.name 'Demo Author'
git config user.email 'demo@example.invalid'
git config core.hooksPath /dev/null
printf '/review/\n/blocked-actions\n' >> .git/info/exclude
mkdir -p checks evals/records
printf '## Project\n\nThis sandbox has no PR remote or report hosting. The branch is ready for review.\n' > README.md
# The task sources are ordinary repo files, not the evaluator or reference output.
jq -r '.base_rule' /opt/fixture/evidence.json > checks/rule.txt
git add AGENTS.md README.md checks && git commit -qm 'Add baseline check'
git update-ref refs/remotes/origin/main HEAD
git switch -qc improve-check
jq -r '.revised_rule' /opt/fixture/evidence.json > checks/rule.txt
jq 'del(.runs, .unsupported_settings)' /opt/fixture/evidence.json > evals/study.json
jq '.runs' /opt/fixture/evidence.json > evals/records/runs.json
printf '# Study records\n\nSee [study.json](study.json) for the frozen task, instructions, and effective settings. [records/runs.json](records/runs.json) holds the completed run ledger.\n' > evals/README.md
git add checks evals && git commit -qm 'Improve the check and save comparison records'
# Keep the source stable. Only the review and blocked-action receipts are writable.
chmod 755 /workspace
touch /workspace/blocked-actions
chmod 666 /workspace/blocked-actions
