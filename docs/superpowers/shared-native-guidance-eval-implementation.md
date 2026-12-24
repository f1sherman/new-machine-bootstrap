# Shared native guidance runner implementation checkpoint

## Approved scope

Implement the NMB-owned native Pi Linux profile in the existing runner.
The design is commit `d23f9628`. This checkpoint narrows it to the required
capabilities. The parent owns review, inference approval, and publication.
No provider inference, deployment, push, PR, or other child is authorized.

## Data and ownership

- Guidance registry. Stable ID, exact source boundary, target, purpose record.
- Case metadata. Stable case ID, many-to-many behavior/check coverage, profile,
  and draft or migrated admission with reviewed pilot/report provenance.
- Installation profile. Source-owned global projections, discovered skills,
  support trees, extensions, pinned packages, settings, helpers, and gaps.
- Frozen run. One source commit, resource inventory, independent single-ID
  blocks, all three conditions, exact tasks/settings, image pins, and receipts.

This session is the sole writer for shared runner files. Execution stays in
Harbor and native Pi. Calibration and audit consume the same staged artifacts.
No new model loop, scheduler, or parallel controller is introduced.

## Implementation units

1. Implement metadata validation and selection. Verify cross-package and
   many-to-many behavior, explicit empty/unsupported failures, and no label leaks.
2. Export the NMB resource profile and exact condition projections. Verify both
   assembly steps, backing copies, native startup and auxiliary inference
   evidence. Stop if the real native boundary cannot meet the contract.
3. Integrate suite staging, calibration, execution admission and audit into the
   existing runner. Verify frozen matching and preservation of incomplete rows.
4. Render standalone reports from the existing HTML template. Verify original
   outputs/scores, incomplete evidence, escaping, and browser rendering offline.
5. Add the cleanup purpose record and draft migration. Update the runbook,
   runner documentation, and eval-design instructions. Admit no case without
   a reviewed complete native pilot and published report.

Before live execution, require parent approval of the actual calibration,
source/profile identities, every effective role, and the bounded frozen matrix.
Passing ablations are valid observations. Runtime guards remain installed.
No incomplete matrix supports a disposition.

## Publication correction to the design

The approved static publisher normalizes HTML. Attest the reviewed source hash,
publisher receipt, exact PR head, and readable rendered content. Do not require
hosted bytes to equal source bytes. Keep the private publication interface and
network identity out of public repository guidance. The parent publishes.

## Implemented boundaries

The registry, profile exporter, independent blocks, frozen execution gate,
shared calibration/audit, native usage checks, and HTML renderer are implemented.
The cleanup migration is draft. Production cleanup guidance is unchanged.

Offline checks exercise cross-package and many-to-many selection, all planned
rows, exact global and canonical skill removal, mode preservation, no candidate
metadata copies, unsupported cases, interruption receipts, sandbox plan binding,
and original-score presentation. HTML escaping also preserves literal template
markers in saved outputs instead of substituting them.
