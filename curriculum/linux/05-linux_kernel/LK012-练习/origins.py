from copy import deepcopy
import json
from pathlib import Path

BASE=Path(__file__).resolve().parent


def load():
    x=json.loads((BASE/'dossier.json').read_text(encoding='utf-8'))
    x['records']=[[x['key'][:],name,value] for name,value in x.pop('receipts').items()]
    x['records'].append([x['key'][:],'consumer',x.pop('consumer')])
    return x


def audit(d):
    receipts={}
    for key, name, value in d['records']:
        if key==d['key']:
            if name in receipts:
                return {'result':'ambiguous:'+name}
            receipts[name]=value
    chain=[]
    for i, (slot, source, position, token) in enumerate(d['ledger']):
        if slot!=i or source not in d['sources'] or not 0<=position<len(d['sources'][source]):
            return {'result':'unresolved-origin:'+str(i)}
        if token!=d['sources'][source][position]:
            return {'result':'origin-conflict:'+str(i)}
        chain.append(token)
    for name in ('handoff','capture'):
        if name not in receipts:
            return {'result':'missing:'+name}
        if receipts[name]!=chain:
            return {'result':'sequence-conflict:'+name}
    action=receipts.get('consumer')
    if action is None:
        return {'result':'text-aligned:missing-consumer'}
    slot=action['slot']
    if not 0<=slot<len(chain) or action['token']!=chain[slot]:
        return {'result':'consumer-conflict'}
    return {'result':'paper-origin-and-receipt-only',
            'origin':d['ledger'][slot][1:3], 'outcome':action['outcome']}


if __name__=='__main__':
    d=load()
    print('baseline',json.dumps(audit(d)))
    changed=deepcopy(d)
    changed['records'][1][0][4]='round-2'
    print('foreign-capture',json.dumps(audit(changed)))
    changed=deepcopy(d)
    changed['records'].pop()
    print('no-consumer',json.dumps(audit(changed)))
