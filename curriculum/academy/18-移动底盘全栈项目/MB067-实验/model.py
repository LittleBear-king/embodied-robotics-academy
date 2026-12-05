import json
from fractions import Fraction as F
from heapq import heappop,heappush
from pathlib import Path


def astar(edges,h,s,t,reopen=True):
    hg={v:F(n) for v,n in h.items()}
    if s not in hg or t not in hg or hg[t]!=0 or min(hg.values())<0:
        raise ValueError('bad heuristic contract')
    adj={v:[] for v in hg}
    for x,y,w in edges:
        if x not in adj or y not in adj or w<=0:
            raise ValueError('bad edge')
        adj[x].append((y,F(w)))
    pq=[(hg[s],F(0),s,(s,))]
    best={s:F(0)}
    closed=set()
    expanded=[]
    while pq:
        _,g,u,trail=heappop(pq)
        if g!=best[u] or (not reopen and u in closed):
            continue
        expanded.append(u)
        closed.add(u)
        if u==t:
            return {'state':'found','cost':g,'route':trail,'expanded':expanded}
        for v,w in adj[u]:
            cand=g+w
            if (reopen or v not in closed) and (v not in best or cand<best[v]):
                best[v]=cand
                heappush(pq,(cand+hg[v],cand,v,trail+(v,)))
    return {'state':'unreachable','expanded':expanded}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps({k:astar(c['edges'],h,'s','t') for k,h in c['heuristics'].items()},
                     default=str,sort_keys=True))
