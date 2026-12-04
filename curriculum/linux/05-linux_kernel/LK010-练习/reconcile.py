import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROLES = {'object-kind':'build-record', 'debug-pair':'static-record', 'irq-resume':'run-record'}


def load():
    return (json.loads((BASE/'packet.json').read_text(encoding='utf-8')),
            {role:(BASE/(role+'.paper')).read_bytes() for role in ('config','object')})


def audit(p, files):
    if p.get('schema') != 'paper-reconciliation/1':
        return {'result':'unsupported-schema'}
    target, doc = p['target'], p['document']
    if any(doc[k] != target[k] for k in ('source','architecture')):
        return {'result':'document-out-of-scope'}
    for role in ('config','object'):
        if role not in files:
            return {'result':'missing-artifact:'+role}
        if hashlib.sha256(files[role]).hexdigest() != p['files'][role]:
            return {'result':'artifact-mismatch:'+role}
    key = [target[k] for k in ('release','source','architecture','batch')]
    key += [p['files'][k] for k in ('config','object')] + [p['window']]
    rows, excluded = [], []
    for topic, category in ROLES.items():
        candidates = [r for r in p['records'] if r[7] == topic]
        matches = [r[-2:] for r in candidates if r[:7] == key and r[8] == category]
        excluded += [r[-2] for r in candidates if r[:7] != key or r[8] != category]
        expected = doc['claims'].get(topic)
        state = ('missing-claim' if expected is None else 'missing-evidence' if not matches
                 else 'ambiguous' if len(matches) > 1 else
                 'aligned' if matches[0][1] == expected else 'conflict')
        rows.append([topic,state,expected,matches])
    return {'result':'paper-package-aligned-only' if all(r[1]=='aligned' for r in rows) else 'hold',
            'rows':rows,'excluded':excluded}


if __name__ == '__main__':
    p, files = load()
    print('baseline',json.dumps(audit(p,files)))
    p['records'] = [r for r in p['records'] if r[-2] != 'R03']
    print('wrong-window-negative',json.dumps(audit(p,files)))
