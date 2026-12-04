import json
from pathlib import Path

BASE=Path(__file__).resolve().parent


def load():
    d=json.loads((BASE/'init.json').read_text(encoding='utf-8'))
    d['records']=[[d['key'][:],*r] for r in d['records']]
    return d


def audit(d):
    def pick(name,event):
        rows=[(seq,value) for key,n,e,seq,value in d['records']
              if key==d['key'] and (n,e)==(name,event)]
        if len(rows)!=1:
            raise ValueError(('ambiguous:' if rows else 'missing:')+name+':'+event)
        return rows[0]
    resource, provider=d['items']['meter']['needs']
    try:
        p0,_=pick(provider,'start')
        p1,rc=pick(provider,'return')
        if p1<=p0:
            return 'order-conflict:provider-return'
        if rc!=0:
            return 'provider-nonzero'
        c0,_=pick('meter','start')
        if d['items'][provider]['level']>d['items']['meter']['level'] or c0<=p1:
            return 'order-conflict:consumer-start'
        r,owner=pick(resource,'ready')
        if owner!=provider:
            return 'wrong-provider'
        if not p1<r<c0:
            return 'readiness-outside-window'
        c1,rc=pick('meter','return')
        if c1<=c0:
            return 'order-conflict:consumer-return'
        if rc!=0:
            return 'consumer-nonzero'
    except ValueError as e:
        return str(e)
    return 'paper-initcall-evidence-only'


if __name__=='__main__':
    d=load()
    print('baseline',audit(d))
    d['records'].pop(2)
    print('return-without-ready',audit(d))
    d=load()
    d['records'][2][3]=45
    print('late-ready',audit(d))
