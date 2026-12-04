"""Exact finite, nonstationary backward recursion and independent enumeration."""
from fractions import Fraction as Q

STAGES=[
    {'s':{'quick':(3,'t'),'prepare':(0,'p')},
     'p':{'finish':(2,'t'),'wait':(0,'p')},'t':{}},
    {'s':{'quick':(2,'t'),'prepare':(0,'p')},
     'p':{'finish':(8,'t'),'wait':(0,'p')},'t':{}},
]
def backward(stages,gamma,boundary):
    if not 0<=gamma<=1: raise ValueError('discount')
    if set(boundary)!={'s','p','t'} or boundary['t']!=0: raise ValueError('boundary')
    table=[dict(boundary)]
    policy=[]
    for edges in reversed(stages):
        if set(edges)!=set(boundary) or edges['t']: raise ValueError('stages')
        old=table[-1]
        values,actions={},{}
        for s,opts in edges.items():
            if any(n not in old for _,n in opts.values()): raise ValueError('successor')
            qs={a:r+gamma*old[n] for a,(r,n) in opts.items()}
            a=max(qs,key=qs.get) if qs else None
            values[s]=qs[a] if a is not None else Q(0)
            actions[s]=a
        table.append(values);policy.append(actions)
    return table[::-1],policy[::-1]

def exhaustive(stages,t,s):
    if t==len(stages) or not stages[t][s]: return [()]
    return [(r,)+tail for r,n in stages[t][s].values() for tail in exhaustive(stages,t+1,n)]

def main():
    g=Q(1,2)
    z=dict.fromkeys(('s','p','t'),Q())
    vals,pol=backward(STAGES,g,z)
    assert vals==[{'s':4,'p':4,'t':0},{'s':2,'p':8,'t':0},z]
    assert [(x['s'],x['p']) for x in pol]==[('prepare','wait'),('quick','finish')]
    for t in range(2):
        for s in z:
            paths=exhaustive(STAGES,t,s)
            assert vals[t][s]==max(sum(g**i*r for i,r in enumerate(p)) for p in paths)
    assert backward(STAGES,g,{**z,'p':Q(10)})[0][1]['p']==8
    # A legitimate boundary payoff of 20 reverses the late action.
    assert backward(STAGES,g,{**z,'p':Q(20)})[1][1]['p']=='wait'
    for fn,why in [(lambda:backward(STAGES,2,z),'discount'),
                   (lambda:backward(STAGES,g,{**z,'t':1}),'boundary'),
                   (lambda:backward([{**STAGES[0],'s':{'bad':(0,'q')}}],g,z),'successor')]:
        try:fn()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('stage0 S/P=4/4; stage1=2/8; exhaustive match; same pose switches with time; 3 rejects passed')
if __name__=='__main__':main()
