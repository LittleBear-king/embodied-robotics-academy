"""Synthetic model discrepancy versus zero solver residual."""
from fractions import Fraction as Q

STATES={'s','p','t'}
GAMMA=Q(1,2)
def model(p):
    if not 0<=p<=1: raise ValueError('probability')
    return {'s':{'now':[(Q(1),3,'t')],'prepare':[(p,0,'p'),(1-p,0,'t')]},
            'p':{'finish':[(Q(1),8,'t')]},'t':{}}
def qvals(g,v,s):
    if set(g)!=STATES or set(v)!=STATES: raise ValueError('state coverage')
    if v['t']!=0: raise ValueError('terminal')
    out={}
    for a,edges in g[s].items():
        if any(p<0 or n not in STATES for p,_,n in edges) or sum(p for p,_,_ in edges)!=1:
            raise ValueError('transition probability')
        out[a]=sum(p*(r+GAMMA*v[n]) for p,r,n in edges)
    return out
def solve(g):
    v=dict.fromkeys(STATES,Q())
    for _ in range(2): v={s:max(qvals(g,v,s).values(),default=Q()) for s in STATES}
    return v
def main():
    estimated,reference=model(Q(1)),model(Q(1,2))
    est,ref=solve(estimated),solve(reference)
    assert est=={'s':4,'p':8,'t':0}
    assert ref=={'s':3,'p':8,'t':0}
    assert all(max(qvals(estimated,est,s).values(),default=0)==est[s] for s in STATES)
    assert qvals(estimated,est,'s')=={'now':3,'prepare':4}
    assert qvals(reference,ref,'s')=={'now':3,'prepare':2}
    divergence=abs(qvals(estimated,ref,'s')['prepare']-qvals(reference,ref,'s')['prepare'])
    assert divergence==GAMMA*Q(1,2)*8==2
    assert est['s']-ref['s']==1
    assert max(abs(max(qvals(reference,est,s).values(),default=0)-est[s]) for s in STATES)==1
    assert ref['s']-qvals(reference,ref,'s')['prepare']==1
    for f,why in [(lambda:model(Q(2)),'probability'),(lambda:qvals(reference,{'s':4,'t':0},'s'),'state coverage'),
                  (lambda:qvals({**reference,'s':{'bad':[(Q(1,2),0,'t')]}},ref,'s'),'transition probability')]:
        try:f()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('zero fitted residual; optimum 4 vs 3; adopted policy realizes 2; transition gap 2; 3 rejects passed')
if __name__=='__main__':main()
