import json
from pathlib import Path

BASE=Path(__file__).resolve().parent
ORDER=('receive','expand','map','enter')


def load():
    doc=json.loads((BASE/'trace.json').read_text(encoding='utf-8'))
    doc['rows']=[[doc['identity'][:],*row] for row in doc['rows']]
    return doc


def count(span, domain):
    if span[0]!=domain or not 0<=span[1]<span[2]<=256:
        raise ValueError('invalid-span')
    return span[2]-span[1]


def audit(doc):
    records={}
    for key,stage,seq,data in doc['rows']:
        if key==doc['identity']:
            if stage in records:
                return 'ambiguous:'+stage
            records[stage]=(seq,data)
    last=-1
    for stage in ORDER:
        if stage not in records:
            return 'missing:'+stage
        seq,data=records[stage]
        if seq<=last:
            return 'order-conflict:'+stage
        last=seq
        if stage=='receive' and data['size']!=3:
            return 'unexpected-input-size'
        if stage=='expand' and data['span']!=doc['expanded']:
            return 'expanded-span-mismatch'
        if stage=='map':
            v,p=data['from'],data['to']
            try:
                if count(v,'window-scale')!=count(p,'storage-scale'):
                    return 'mapping-length-mismatch'
            except ValueError:
                return 'invalid-mapping-domain-or-span'
            e=doc['entry']
            if e[0]!=v[0] or not (v[1]<=e[1]<e[2]<=v[2]):
                return 'entry-not-covered'
            off=e[1]-v[1]
            first,last_mapped=p[1]+off,p[1]+off+(e[2]-e[1])
            expanded=doc['expanded']
            if not expanded[1]<=first<last_mapped<=expanded[2]:
                return 'mapped-bytes-outside-expansion'
            if data['kind']!='fetch':
                return 'mapping-kind-mismatch'
        if stage=='enter' and data['span']!=doc['entry']:
            return 'entry-span-mismatch'
    return 'paper-entry-chain-only'


if __name__=='__main__':
    d=load()
    print('baseline',audit(d))
    d['rows'][1][0][3]='round-2'
    print('foreign-expansion',audit(d))
    d=load()
    d['rows'].pop(2)
    print('missing-map',audit(d))
