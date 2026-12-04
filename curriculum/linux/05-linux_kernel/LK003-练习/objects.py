import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
RULES = ('parent.paper', 'child.paper')


def load():
    return dict({n: (BASE / n).read_bytes() for n in RULES},
                packet=json.loads((BASE / 'evidence.json').read_text(encoding='utf-8')))


def plan(c):
    route, meter, note = (c[k] for k in ('DESK_ROUTE', 'DESK_METER', 'DESK_NOTE'))
    if route not in ('n', 'y') or note not in ('n', 'y') or meter not in ('n', 'm', 'y'):
        raise ValueError('unsupported-value')
    if route == 'n' or meter == 'n':
        return {'kind': 'not-visited' if route == 'n' else 'omitted',
                'target': None, 'members': []}
    members = ['core.o', 'codec.o'] + (['note.o'] if note == 'y' else [])
    kind, suffix = ('module', '.ko') if meter == 'm' else ('builtin', '.o')
    return {'kind': kind, 'target': 'meter/desk_meter' + suffix, 'members': members}


def audit(doc):
    p = doc['packet']
    if any(hashlib.sha256(doc[n]).hexdigest() != p['rules'].get(n) for n in RULES):
        return {'status': 'rule-fingerprint-mismatch'}
    evidence = p['inventory']
    if evidence['identity'] != p['identity']:
        return {'status': 'identity-mismatch'}
    predicted = plan(p['choices'])
    comparable = {k: evidence[k] for k in predicted}
    return {'status': ('inventory-consistent-only' if comparable == predicted
                       else 'inventory-mismatch'), 'plan': predicted}


if __name__ == '__main__':
    docs = load()
    print('baseline', json.dumps(audit(docs)))
    for route, meter, note in [('n', 'y', 'y'), ('y', 'n', 'y'), ('y', 'y', 'n')]:
        print(route, meter, note, json.dumps(plan(
            dict(zip(('DESK_ROUTE', 'DESK_METER', 'DESK_NOTE'), (route, meter, note))))))
