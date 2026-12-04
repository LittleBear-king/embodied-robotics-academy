"""Synthetic delayed paper readings; no actual thresholds or device actions."""
from itertools import product

def summary(obs, error, age, slope, horizon, limit):
    if None in (obs,error,age,slope,horizon):
        return None,None,"unresolved","unresolved"
    r=error+age*slope
    now=(obs-r,obs+r)
    later=(now[0]-horizon*slope,now[1]+horizon*slope)
    return (now,later,
            "below" if now[1]<limit else "at-or-above" if now[0]>=limit else "unresolved",
            "below-throughout" if later[1]<limit else "not-proved")

def oracle(obs,error,age,slope,horizon,limit):
    if any(x is None for x in (obs,error,age,slope,horizon)):
        return None,None,"unresolved","unresolved"
    def step(states):
        return {x+d for x in states for d in range(-slope,slope+1)}
    known=set(range(obs-error,obs+error+1))
    for _ in range(age):
        known=step(known)
    seen=set(known)
    tail=set(known)
    for _ in range(horizon):
        tail=step(tail)
        seen|=tail
    possible={x>=limit for x in known}
    return ((min(known),max(known)),(min(seen),max(seen)),
            {frozenset({True}):"at-or-above",frozenset({False}):"below",
             frozenset({True,False}):"unresolved"}[frozenset(possible)],
            "not-proved" if any(x>=limit for x in seen) else "below-throughout")

def need(flag,case):
    if not flag:
        raise RuntimeError(case)

def main():
    anchors=(
       ((10,0,0,0,0,10),((10,10),(10,10),"at-or-above","not-proved")),
       ((8,0,1,1,0,10),((7,9),(7,9),"below","below-throughout")),
       ((8,0,1,1,1,10),((7,9),(6,10),"below","not-proved")),
       ((8,1,1,1,0,10),((6,10),(6,10),"unresolved","not-proved")),
       ((14,1,1,2,0,10),((11,17),(11,17),"at-or-above","not-proved")),
       ((9,0,None,1,2,10),(None,None,"unresolved","unresolved")),
       ((9,0,1,None,2,10),(None,None,"unresolved","unresolved")),
       ((9,0,1,0,3,10),((9,9),(9,9),"below","below-throughout")),
    )
    for args,answer in anchors:
        need(summary(*args)==oracle(*args)==answer,("anchor",args))
    n=0
    for args in product(range(6,12),(0,1,2,None),(0,1,2,None),
                        (0,1,2,None),(0,1,2,None),range(8,13)):
        got=summary(*args)
        need(got==oracle(*args),("grid",args))
        if got[0] is not None:
            need(got[1][0]<=got[0][0]<=got[0][1]<=got[1][1],("containment",args))
        n+=1
    print(f"anchors={len(anchors)} cases={n} hardware=not-run")
    print("example",summary(8,0,1,1,1,10))
if __name__ == "__main__":
    main()
