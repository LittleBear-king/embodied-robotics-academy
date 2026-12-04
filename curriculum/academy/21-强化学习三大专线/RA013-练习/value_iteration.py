"""Offline discounted value iteration; deterministic declared model."""
from fractions import Fraction as F

G={'s': {'exit':(3,'t'),'prepare':(0,'p')},
   'p': {'exit':(1,'t'),'repeat':(2,'p')},
   't': {}}
GAMMA=F(3,4)

def check(model,gamma,values):
    if not 0<=gamma<1: raise ValueError('discount')
    if set(model)!=set(values): raise ValueError('state keys')
    if any(n not in model for acts in model.values() for _,n in acts.values()):
        raise ValueError('unknown successor')
    if any(values[s] for s,acts in model.items() if not acts):
        raise ValueError('terminal value')

def sweep(model,gamma,values):
    check(model,gamma,values)
    result={}
    for s,acts in model.items():
        result[s]=max((F(r)+gamma*values[n] for r,n in acts.values()),default=F())
    return result

def residual(model,gamma,values):
    out=sweep(model,gamma,values)
    return max(abs(out[s]-v) for s,v in values.items())

def main():
    steps=[{s:F() for s in G}]
    for _ in range(4): steps.append(sweep(G,GAMMA,steps[-1]))
    assert [(r['s'],r['p']) for r in steps]==[(0,0),(3,2),(3,F(7,2)),(3,F(37,8)),(F(111,32),F(175,32))]
    optimum={'s':F(6),'p':F(8),'t':F(0)}
    assert residual(G,GAMMA,optimum)==0
    assert residual(G,GAMMA,steps[3])==F(27,32)
    assert max(abs(optimum[s]-steps[3][s]) for s in G)==F(27,8)
    assert steps[2]==sweep(dict(reversed(list(G.items()))),GAMMA,steps[1])
    for fn,why in [(lambda:sweep(G,1,steps[0]),'discount'),
                   (lambda:sweep(G,GAMMA,{**steps[0],'t':1}),'terminal value'),
                   (lambda:sweep({**G,'s':{'bad':(0,'q')}},GAMMA,steps[0]),'unknown successor')]:
        try:fn()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('S/P fixed point 6/8; four synchronous sweeps; residual 27/32 bounds error 27/8; 3 rejects passed')
if __name__=='__main__': main()
