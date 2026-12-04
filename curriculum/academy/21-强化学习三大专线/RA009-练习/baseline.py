"""Synthetic side-to-side map: deterministic local versus full-graph baselines."""
from collections import deque
from dataclasses import dataclass

MOVES=((1,0),(0,1),(-1,0),(0,-1))
STEP_LIMIT=6

@dataclass(frozen=True)
class World:
    name:str
    group:str
    split:str
    start:tuple[int,int]
    goal:tuple[int,int]
    blocked:frozenset[tuple[int,int]]

def inside(w,s):
    return 0<=s[0]<3 and 0<=s[1]<3 and s not in w.blocked
def nexts(w,s):
    return [(s[0]+x,s[1]+y) for x,y in MOVES if inside(w,(s[0]+x,s[1]+y))]
def local(w,s):
    distance=lambda p:sum(abs(x-y) for x,y in zip(p,w.goal))
    return min([s]+nexts(w,s),key=distance)
def graph(w,s):
    queue=deque([(s,())])
    seen={s}
    while queue:
        p,path=queue.popleft()
        if p==w.goal: return path[0] if path else s
        for q in nexts(w,p):
            if q not in seen:
                seen.add(q)
                queue.append((q,path+(q,)))
    return s
def run(w,policy):
    if not inside(w,w.start) or not inside(w,w.goal): raise ValueError('invalid endpoint')
    trace=[w.start]
    for _ in range(STEP_LIMIT):
        if trace[-1]==w.goal: break
        s=policy(w,trace[-1])
        if s not in [trace[-1]]+nexts(w,trace[-1]): raise ValueError('illegal action')
        trace.append(s)
    return trace[-1]==w.goal,tuple(trace)
def check_worlds(worlds):
    groups={}
    for w in worlds:
        if groups.setdefault(w.group,w.split)!=w.split: raise ValueError('split leak')
def main():
    open_=World('open','A','train',(0,0),(2,0),frozenset())
    obstacle=World('detour','B','test',(0,0),(2,0),frozenset({(1,0)}))
    check_worlds([open_,obstacle])
    assert run(open_,local)==(True,((0,0),(1,0),(2,0)))
    assert run(obstacle,local)==(False,((0,0),)*7)
    assert run(obstacle,graph)==(True,((0,0),(0,1),(1,1),(2,1),(2,0)))
    assert run(obstacle,graph)==run(obstacle,graph)
    for fn,why in [(lambda:run(obstacle,lambda w,s:(2,0)),'illegal action'),
                   (lambda:check_worlds([open_,World('copy','A','test',open_.start,open_.goal,frozenset())]),'split leak')]:
        try: fn()
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('open greedy=2 steps; blocked greedy=6 waits; graph=4 steps; illegal action and split leak rejected')
if __name__=='__main__': main()
