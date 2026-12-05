import json
from fractions import Fraction as F
from pathlib import Path


def first(foot,obstacle,start,end):
    low,high=F(0),F(1)
    for (f0,f1),(o0,o1),p,q in zip(foot,obstacle,start,end):
        a,b=F(o0)-F(f1),F(o1)-F(f0)
        p,q=F(p),F(q)
        if p==q:
            if not a<=p<=b:
                return None
        else:
            lo,hi=sorted(((a-p)/(q-p),(b-p)/(q-p)))
            low,high=max(low,lo),min(high,hi)
            if low>high:
                return None
    return low


def report(foot,obstacle,path):
    segments=list(zip(path,path[1:]))
    if not segments:
        raise ValueError('provide at least one mathematical segment')
    length=sum(abs(F(y)-F(x)) for a,b in segments for x,y in zip(a,b))
    for i,(a,b) in enumerate(segments):
        t=first(foot,obstacle,a,b)
        if t is not None:
            return {'state':'closed_contact','L1':length,'segment':i,'parameter':t}
    return {'state':'model_clear','L1':length}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps({k:report(c['foot'],c['obstacle'],c[k]) for k in ('direct','alternative')},
                     sort_keys=True,default=str))
