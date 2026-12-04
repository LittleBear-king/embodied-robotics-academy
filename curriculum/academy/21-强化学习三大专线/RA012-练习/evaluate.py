"""Fixed-policy evaluation for a one-state loop and an absorbing terminal."""
from fractions import Fraction as Q

REWARDS={'hold':1,'leave':3}
def prob(gamma,p):
    if not 0<=gamma<1 or not 0<=p<=1: raise ValueError('domain')
def exact(gamma,p):
    prob(gamma,p)
    return (p*REWARDS['hold']+(1-p)*REWARDS['leave'])/(1-gamma*p)
def iterate(gamma,p,steps,initial=Q(0)):
    prob(gamma,p)
    if steps<0: raise ValueError('steps')
    v=initial
    for _ in range(steps):
        v=p*(1+gamma*v)+(1-p)*3
    return v
def policy_value(gamma,p,tickets):
    prob(gamma,p)
    if not tickets or any(not 0<=t<1 for t in tickets): raise ValueError('tickets')
    total=Q(0)
    for n,t in enumerate(tickets):
        total+=gamma**n*(1 if t<p else 3)
        if t>=p: return total,True
    return total,False

def main():
    g,p=Q(1,2),Q(1,2)
    assert exact(g,p)==Q(8,3)
    assert [iterate(g,p,k) for k in range(4)]==[0,2,Q(5,2),Q(21,8)]
    err=abs(exact(g,p)-iterate(g,p,3))
    assert err==Q(1,24)
    assert exact(g,Q(0))==3 and exact(g,Q(1))==2
    assert policy_value(g,p,[Q(3,4)])==(3,True)
    assert policy_value(g,p,[Q(1,4),Q(3,4)])==(Q(5,2),True)
    assert policy_value(g,p,[Q(1,4)])==(1,False)
    for f,why in [(lambda:exact(1,p),'domain'),(lambda:exact(g,Q(3,2)),'domain'),
                  (lambda:policy_value(g,p,[Q(1)]),'tickets')]:
        try:f()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('fixed mixture=8/3; iterates 0,2,5/2,21/8; greedy is different policy=3; truncated tail marked; 3 rejects passed')
if __name__=='__main__':main()
