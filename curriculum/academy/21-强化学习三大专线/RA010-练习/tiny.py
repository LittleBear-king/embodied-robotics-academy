"""Manually enumerable synthetic finite DAG with independent task result."""
from fractions import Fraction as Q

GRAPH={
'S': {'quick': ('T',2,False), 'invest': ('P',0,False)},
'P': {'finish': ('T',6,True), 'cancel': ('T',0,False)},
'T': {}
}

def enumerate_paths(graph,s,remaining):
    if s not in graph: raise ValueError('unknown state')
    if remaining<0: raise ValueError('negative budget')
    if not graph[s] or remaining==0: return [((),(),False)]
    out=[]
    for action,(n,r,ok) in graph[s].items():
        for actions,rs,tail_ok in enumerate_paths(graph,n,remaining-1):
            out.append(((action,)+actions,(r,)+rs,ok or tail_ok))
    return out

def score(rs,gamma):
    if not 0<=gamma<=1: raise ValueError('gamma')
    return sum((gamma**i*r for i,r in enumerate(rs)),Q(0))

def main():
    rows=enumerate_paths(GRAPH,'S',2)
    assert rows==[(('quick',),(2,),False),(('invest','finish'),(0,6),True),(('invest','cancel'),(0,0),False)]
    assert [score(r,Q(1,4)) for _,r,_ in rows]==[2,Q(3,2),0]
    assert [score(r,Q(1,2)) for _,r,_ in rows]==[2,3,0]
    assert enumerate_paths(GRAPH,'S',1)[1]==(('invest',),(0,),False)
    assert len([x for x in rows if x[2]])==1
    for f,why in [(lambda:enumerate_paths(GRAPH,'bad',2),'unknown state'),
                  (lambda:enumerate_paths(GRAPH,'S',-1),'negative budget')]:
        try: f()
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('tiny paths=3; 1 task success; gamma=1/4 quick wins; gamma=1/2 invest-finish wins; budget check passed')
if __name__=='__main__': main()
