"""Independently verify a finite exact baseline by enumerating deterministic policies."""
from fractions import Fraction as F
from itertools import product

G={'s':{'now':(2,'t'),'prepare':(0,'p')},
   'p':{'exit':(1,'t'),'finish':(6,'t')},
   't':{}}
def backward(g,gamma,horizon):
    if not 0<=gamma<=1 or horizon<0: raise ValueError('domain')
    if any(n not in g for acts in g.values() for _,n in acts.values()):
        raise ValueError('successor')
    v=dict.fromkeys(g,F())
    for _ in range(horizon):
        v={s:max((r+gamma*v[n] for r,n in opts.values()),default=F()) for s,opts in g.items()}
    return v
def enumerate_policies(g,gamma,horizon):
    keys=[(t,s) for t in range(horizon) for s in g if g[s]]
    best={s:None for s in g}
    for choices in product(*(g[s] for t,s in keys)):
        rule=dict(zip(keys,choices))
        for start in g:
            s=start; value=F()
            for t in range(horizon):
                if not g[s]: break
                r,s=g[s][rule[t,s]]
                value+=gamma**t*r
            if best[start] is None or value>best[start]:best[start]=value
    return best

def main():
    for h in range(4):
        for g in (F(0),F(1,4),F(1,2),F(1)):
            assert backward(G,g,h)==enumerate_policies(G,g,h)
    assert backward(G,F(1,2),2)=={'s':3,'p':6,'t':0}
    assert backward(G,F(1,4),2)['s']==2
    assert backward(G,F(1,2),1)['s']==2
    mistaken=backward({**G,'s':{'now':(2,'t'),'prepare':(0,'t')}},F(1,2),2)
    assert mistaken['s']==2!=backward(G,F(1,2),2)['s']
    for f,why in [(lambda:backward(G,F(1),-1),'domain'),
                  (lambda:backward({**G,'s':{'oops':(2,'unknown')}},F(1,2),1),'successor')]:
        try:f()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('16 exact grids match exhaustive policies; true S/P=3/6; wrong-but-valid graph S=2; 2 rejects passed')
if __name__=='__main__':main()
