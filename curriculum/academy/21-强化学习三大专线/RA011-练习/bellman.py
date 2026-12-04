"""Exact finite Bellman backups, plus a stochastic clairvoyance counterexample."""
from fractions import Fraction as Q
from functools import cache

P={
 's': {'now': [(Q(1),'t',2)], 'prepare':[(Q(1),'p',0)]},
 'p': {'finish':[(Q(1),'t',6)],'cancel':[(Q(1),'t',0)]},
 't': {},
}
def solve(graph,gamma):
    if not 0<=gamma<=1: raise ValueError('gamma')
    for acts in graph.values():
        for edges in acts.values():
            if any(p<=0 or n not in graph for p,n,_ in edges) or sum(p for p,_,_ in edges)!=1:
                raise ValueError('transition')
    @cache
    def v(s,h):
        if s not in graph or h<0: raise ValueError('domain')
        if h==0 or not graph[s]: return Q(0)
        qs=[sum(p*(r+gamma*v(n,h-1)) for p,n,r in edges) for edges in graph[s].values()]
        return max(qs)
    return v

def main():
    v=solve(P,Q(1,2))
    assert [v('s',1),v('s',2),v('p',1),v('t',9)]==[2,3,6,0]
    x={'s':{'a':[(Q(1,2),'t',2),(Q(1,2),'t',0)],
            'b':[(Q(1,2),'t',0),(Q(1,2),'t',2)]},'t':{}}
    assert solve(x,Q(1,2))('s',1)==1
    # Two shared tickets: maximizing after seeing the outcome is not an admissible policy.
    assert sum(max(x['s'][a][i][2] for a in ('a','b')) for i in (0,1))/2==2
    for f,why in [(lambda:solve({'s':{'a':[(Q(1,2),'s',0)]}},Q(1,2)),'transition'),
                  (lambda:v('s',-1),'domain'),(lambda:solve(P,Q(-1)),'gamma')]:
        try:f()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('V(s,1)=2 V(s,2)=3 V(p,1)=6; legal stochastic backup=1 vs clairvoyant=2; 3 rejects passed')
if __name__=='__main__':main()
