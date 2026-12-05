"""Classroom resource tokens, not actual data acquisition or training."""
from itertools import product

ROOTS=((0,1,1,1),(0,1,2,3),(0,2,1,5),
       (1,2,2,2),(1,3,1,6),(1,1,3,4))

def must(ok, info):
    if not ok:
        raise RuntimeError(info)

def frontier(rows):
    state={(0,0,0):0}
    for s,a,b,v in rows:
        nxt={}
        for (x,y,seen),value in state.items():
            for da,db,bit,extra in ((0,0,0,0),(a,b,0,v),
                                     (a,b,1<<s,0),(a,b,4<<s,0)):
                key=(x+da,y+db,seen|bit)
                nxt[key]=max(nxt.get(key,-1),value+extra)
        state=nxt
    return state

def direct(rows):
    witnessed=[]
    for assignment in product(range(4),repeat=len(rows)):
        fitting=[i for i,r in enumerate(assignment) if r==1]
        calibration={rows[i][0] for i,r in enumerate(assignment) if r==2}
        check={rows[i][0] for i,r in enumerate(assignment) if r==3}
        if calibration!={0,1} or check!={0,1}:
            continue
        used=[i for i,r in enumerate(assignment) if r]
        a=sum(rows[i][1] for i in used)
        b=sum(rows[i][2] for i in used)
        gain=sum(rows[i][3] for i in fitting)
        witnessed.append((a,b,gain,assignment))
    return witnessed

def value(points, a,b):
    return max((g for x,y,g in points if x<=a and y<=b),default=None)

def main():
    s=frontier(ROOTS)
    f=[(x,y,g) for (x,y,m),g in s.items() if m==15]
    d=direct(ROOTS)
    must(value(f,5,5) is None,'unfunded')
    for a,b,g in ((7,7,0),(8,7,0),(8,8,5),(9,9,6),(10,10,11)):
        must(value(f,a,b)==g,(a,b,g))
    just_greedy=tuple(r for i,r in enumerate(ROOTS) if i not in (2,4))
    must(not any(a<=5 and b<=6 for a,b,_,_ in direct(just_greedy)),
         'greedy reserve failure')
    cases=0
    for mask in product((0,1),repeat=6):
        rows=tuple(r for flag,r in zip(mask,ROOTS) if flag)
        dp=frontier(rows)
        fast=[(x,y,g) for (x,y,m),g in dp.items() if m==15]
        exhaustive=[(x,y,g) for x,y,g,_ in direct(rows)]
        for a,b in product(range(11),repeat=2):
            must(value(fast,a,b)==value(exhaustive,a,b),(mask,a,b))
            cases+=1
    must(cases==7744,cases)
    print('budget (5,5)=INFEASIBLE; (7,7)=0; (8,7)=0; (8,8)=5; (9,9)=6; (10,10)=11')
    print('highest standalone gain 6 cannot fit as training at (8,8)')
    print(f'independent DP-vs-role enumeration checks={cases}')

if __name__=='__main__':
    main()
