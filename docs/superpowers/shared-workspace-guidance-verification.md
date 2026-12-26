# Shared workspace guidance: verification

Date: 2026-10-25.

## Change and limits

The Pi base now names the shared setup and cleanup tools. The Claude base uses the same rules and retains its timeout and tmux registration details. Codex inherits the assembled Claude instructions. No lifecycle helper or guard changed.

The review found a real setup mismatch. Its cleanup concern needs a narrower conclusion: the helper intentionally rejects unpublished changes absent from main. This change explains that limit; it does not add permission to discard work.

## Actual script boundary

Ran the production `repo-start` and `repo-end` scripts in temporary Git repositories with a local bare remote and isolated home directory. The run verified:

- Setup created the expected isolated branch and working directory.
- Integrated work cleaned up successfully through `repo-end`.
- Normal cleanup rejected unpublished unique work and preserved its bytes and branch reference.
- Closed cleanup rejected the same work because no published branch existed.
- No unpublished branch was pushed to make cleanup possible.

The existing callback behavior suite also passed. It checks provider proof, errors, timeouts, and preservation after failed proof. This is supporting regression evidence, not evidence that new prose changes runtime code.

## Unicode trace repair

PR review found that `strace` emits C byte strings, not JSON strings. A real-container handoff containing `café ☃` reproduced the crash before changing the grader. Saved the complete failing trace and its trial state under ignored `tmp/workspace-guidance/unicode-before/`. Full trace SHA-256: `0f5afe5e32a338c358ef9e6af2eb973aedbe21748aba96e8e2e3492c58207d59`.

The smallest complete failing region is committed as `tests/fixtures/workspace-guidance-unicode.trace`. It retains the exact two syscall lines, including escaped quotes and octal UTF-8 bytes. Fixture SHA-256: `b06fad6aed0e6684d3960a33b41a0e0379e4479f7215b64912893dfa7fdf85d1`.

The grader now decodes C escapes to bytes, then decodes UTF-8. It distinguishes literal backslashes from encoded help flags. Twelve offline tests pass. All six real-container checks pass, including the original Unicode handoff. The same saved failing trial grades successfully, and offline replay leaves all 30 existing assessments unchanged. No candidate output was regenerated. Both failure and recovery runs left no owned containers.

## Deployment

No live provisioning, real abandoned-work deletion, automatic repair registration, or retained-session modification was performed. Source verification does not prove deployment or future agent adherence. After merge, normal provisioning must install the base fragments before new sessions receive them.
