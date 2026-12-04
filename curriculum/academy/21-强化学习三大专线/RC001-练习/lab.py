"""RC001, standard library only. Nonphysical, exhaustive tiny desktop simulator."""
from collections import deque
from itertools import product
from pathlib import Path
import csv, sys
W,H=7,5
REFERENCE=(0,2); GOAL=(6,2)
MOVES={'R':(1,0),'U':(0,1),'D':(0,-1),'L':(-1,0),'S':(0,0)}
def wall(gap): return {(3,y) for y in range(H) if y!=gap}
def step(p,a,g):
    x,y=p; dx,dy=MOVES[a]; q=x+dx,y+dy
    if not(0<=q[0]<W and 0<=q[1]<H) or q in wall(g): return p,True
    return q,False
def plan(p,g):
    todo=deque([(p,'')]); seen={p}
    while todo:
        v,s=todo.popleft()
        if v==GOAL:return s
        for a in 'RUDL':
            q,bad=step(v,a,g)
            if not bad and q not in seen:seen.add(q);todo.append((q,s+a))
    raise ValueError('unreachable')
DEMO=plan(REFERENCE,3)
# Dataset: all expert transitions from left edge except y=1,3 (held-out starts).
training=[]
for g,y in product((1,3),(0,2,4)):
    p=(0,y)
    for a in plan(p,g):
        training.append((g,p,a));p=step(p,a,g)[0]
def nearest(p,g):
    # rows ordered by training episode then time for deterministic distance ties
    return min((abs(x-p[0])+abs(y-p[1]),i,a) for i,(h,(x,y),a) in enumerate(training) if h==g)[2]
def run(policy,start,g,drop,budget=20):
    p=start;hit=0;acts='';dist=0
    for t in range(budget):
        a=({'replay':lambda:DEMO[t] if t<len(DEMO) else 'S',
            'nearest':lambda:nearest(p,g),'planner':lambda:plan(p,g)[0],
            'blind':lambda:plan(p,3)[0] if p not in wall(3) else 'R'}[policy])()
        q,bad=step(p,a,g);hit+=int(bad)
        if t!=drop:dist+=int(q!=p);p=q
        acts+=a
        if p==GOAL:break
    prefix=sum(a==b for a,b in zip(acts,DEMO))/max(len(acts),len(DEMO))
    return p==GOAL,hit,len(acts),dist,round(prefix,4),acts
def main():
    opts=('replay','nearest','blind','planner')
    cases=[('calibration',REFERENCE,3,-1)]
    cases += [('holdout',(0,y),g,d) for y,g,d in product((1,3),(1,3),(-1,2))]
    rows=[]
    for split,start,g,d in cases:
        for pol in opts:
            reached,hit,t,dist,match,acts=run(pol,start,g,d)
            rows.append((split,str(start),g,d,pol,reached,hit,reached and hit==0,t,dist,match,acts))
    for pol in opts:
        h=[r for r in rows if r[0]=='holdout' and r[4]==pol]
        print(pol,'contract',sum(r[7] for r in h),'/',len(h),'attempted contacts',sum(r[6] for r in h))
    assert all(r[7] for r in rows if r[4]=='planner')
    assert next(r for r in rows if r[4]=='replay' and r[0]=='calibration')[10]==1
    assert any(not r[7] for r in rows if r[4]=='replay')
    assert any(r[5] and r[10]<1 for r in rows if r[4]=='planner')
    for g in (1,3):
        for x,y in product(range(W),range(H)):
            p=x,y
            if p in wall(g):continue
            s=plan(p,g)
            for a in s:
                p,b=step(p,a,g);assert not b
            assert p==GOAL
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('w',encoding='utf-8',newline='') as f:
            out=csv.writer(f);out.writerow(('split','start','gap','drop','policy','goal','blocked_commands','contract','steps','moves','demo_match','commands'));out.writerows(rows)
if __name__=='__main__':main()
