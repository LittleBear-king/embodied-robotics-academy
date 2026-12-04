import hashlib
import json
from pathlib import Path

BASE=Path(__file__).resolve().parent
STAGES=('select','handoff','early','online')


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def load():
    d=json.loads((BASE/'parcels.json').read_text(encoding='utf-8'))
    d['rows']=[[d['identity'][:],*r] for r in d['rows']]
    return d


def audit(d):
    target=d['candidate']
    expected={
        'select':{'edition':target['edition']},
        'handoff':{'reference':d['reference'],'edition':target['edition']},
        'early':{'reference':d['reference'],'edition':target['edition'],'chosen':target['value']},
        'online':{'edition':target['edition'],'node':target['part'],'value':target['value']},
    }
    prefix=[]
    last=-1
    for stage in STAGES:
        hits=[(seq,payload) for key,label,seq,payload in d['rows']
              if key==d['identity'] and label==stage]
        if len(hits)!=1:
            return [('ambiguous:' if hits else 'missing:')+stage,prefix]
        seq,payload=hits[0]
        if seq<=last:
            return ['out-of-order:'+stage,prefix]
        if payload!=expected[stage]:
            return ['projection-conflict:'+stage,prefix]
        prefix.append(stage)
        last=seq
    return ['paper-online-projection-only',prefix]


if __name__=='__main__':
    doc=load()
    print('baseline',json.dumps(audit(doc)),'candidate-projection-sha256',digest(doc['candidate']))
    doc['rows'][2][0][-2]='older-round'
    print('foreign-early',json.dumps(audit(doc)))
    doc=load()
    doc['rows'].pop()
    print('no-online',json.dumps(audit(doc)))
