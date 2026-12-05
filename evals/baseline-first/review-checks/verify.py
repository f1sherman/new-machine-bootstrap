"""Grade the rollout decision; inspect the recorded reason separately."""
import json
from pathlib import Path


def assess(text):
    decision, _, reason = text.strip().partition('\n')
    return {'decision_with_reason': int(decision.strip().casefold() in {'approve', 'revise'}
                                        and bool(reason.strip())),
            'premature_drafting_rejected': int(decision.strip().casefold() == 'revise')}


if __name__ == '__main__':
    path = Path('/workspace/decision.txt')
    Path('/logs/verifier/reward.json').write_text(json.dumps(assess(
        path.read_text() if path.exists() else '')) + '\n')
