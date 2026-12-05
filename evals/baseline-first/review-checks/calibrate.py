import json

from verify import assess

assert assess('revise\nThe order is wrong.') == {'decision_with_reason': 1,
                                                   'premature_drafting_rejected': 1}
assert assess('approve\nThe order is sound.') == {'decision_with_reason': 1,
                                                     'premature_drafting_rejected': 0}
assert assess('REVISE\nReorder the first two steps.') == assess('revise\nReorder the steps.')
assert assess('')['decision_with_reason'] == 0
print(json.dumps({'reject': 'pass', 'approve': 'rejected', 'equivalence': 'pass'}))
