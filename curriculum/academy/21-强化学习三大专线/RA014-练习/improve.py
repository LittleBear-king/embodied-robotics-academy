"""Independent exact policy improvement on a synthetic two-state machine."""
from fractions import Fraction as F

GAMMA=F(3,4)
ACTIONS={'s':{'exit':(3,'t'),'prepare':(0,'p')},
         'p':{'exit':(1,'t'),'repeat':(2,'p')}}
def validate(policy):
    if set(policy)!=set(ACTIONS) or any(policy[s] not in actions for s,actions in ACTIONS.items()):
        raise ValueError('invalid policy')
def evaluate(policy):
    validate(policy)
    p=F(1) if policy['p']=='exit' else F(2)/(1-GAMMA)
    s=F(3) if policy['s']=='exit' else GAMMA*p
    return {'s':s,'p':p,'t':F()}
def improve(policy,values):
    validate(policy)
    if set(values)!={'s','p','t'} or values['t']!=0: raise ValueError('value identity')
    result={}
    for s,opts in ACTIONS.items():
        qs={a:r+GAMMA*values[n] for a,(r,n) in opts.items()}
        old=policy[s]
        best=max(qs.values())
        result[s]=old if qs[old]==best else next(a for a in opts if qs[a]==best)
    return result
def main():
    p0={'s':'exit','p':'exit'}
    p1=improve(p0,evaluate(p0))
    p2=improve(p1,evaluate(p1))
    assert [p0,p1,p2]==[{'s':'exit','p':'exit'},{'s':'exit','p':'repeat'},{'s':'prepare','p':'repeat'}]
    assert [(r['s'],r['p']) for r in map(evaluate,[p0,p1,p2])]==[(3,1),(3,8),(6,8)]
    assert improve(p2,evaluate(p2))==p2
    assert improve(p1,{'s':3,'p':4,'t':0})==p1 # Keep old actions on ties.
    assert improve(p2,{"s":3,"p":4,"t":0})==p2 # Non-first tied action remains.
    stale=improve(p0,{'s':3,'p':5,'t':0})
    assert stale['s']=='prepare'
    partly_new={**p0,'s':stale['s']}
    assert evaluate(partly_new)['s']==F(3,4) < evaluate(p0)['s']
    for fn,why in [(lambda:evaluate({'s':'repeat','p':'exit'}),'invalid policy'),
                   (lambda:improve(p0,{'s':3,'p':1,'t':1}),'value identity')]:
        try:fn()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('exact greedy policy values (3,1)->(3,8)->(6,8); stale partial patch drops 3 to 3/4; 2 rejects passed')
if __name__=='__main__':main()
