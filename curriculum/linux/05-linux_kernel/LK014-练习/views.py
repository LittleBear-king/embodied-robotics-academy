import json
from pathlib import Path

BASE=Path(__file__).resolve().parent


def load():
    d=json.loads((BASE/'desk.json').read_text(encoding='utf-8'))
    d['rows']=[[d['key'][:],*r] for r in d['rows']]
    return d


def audit(d):
    signs={}
    for key,event,kind,route,seq,token in d['rows']:
        if key==d['key'] and route==d['route']:
            signs.setdefault((event,kind),[]).append((seq,token))
    def pick(event,kind):
        label=event+':'+kind
        hits=signs.get((event,kind),[])
        if len(hits)!=1:
            raise ValueError(('ambiguous:' if hits else 'missing:')+label)
        return hits[0]
    try:
        steps=[('request','early'),('register','early'),('message','early'),
               ('receive','early'),('register','normal'),('retire','early'),
               ('message','normal'),('receive','normal')]
        position=-1
        for event, kind in steps:
            seq, token=pick(event,kind)
            if seq<=position:
                return 'order-conflict:'+event+':'+kind
            position=seq
            if event=='receive' and pick('message',kind)[1]!=token:
                return 'marker-conflict:'+kind
    except ValueError as e:
        return str(e)
    return 'paper-console-visibility-only'


if __name__=='__main__':
    d=load()
    print('baseline',audit(d))
    d['rows'].pop(3)
    print('missing-capture',audit(d))
    d=load()
    d['rows'][3][0][-1]='round-1'
    print('wrong-round',audit(d))
