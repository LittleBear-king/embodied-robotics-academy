"""Offline PSI reasoning with synthetic task masks and counter snapshots."""
from fractions import Fraction
from itertools import product
import json
from sys import argv

def totals(pattern, step=10):
    if type(step) is not int or step <= 0:
        raise ValueError("step")
    some=full=task=0
    for active, wait in pattern:
        if type(active) is not int or type(wait) is not int or active < 0 or wait < 0 or wait & ~active:
            raise ValueError("mask")
        some+=bool(wait)*step
        full+=bool(active and wait==active)*step
        task+=wait.bit_count()*step
    return [some,full,task]

def delta(a,b):
    if a is None or b is None:
        return ["unknown","missing"]
    ident, t, some, full = a
    ident1, t1, some1, full1 = b
    if not ident or ident!=ident1:
        return ["unknown","identity"]
    vals=(t,t1,some,some1,full,full1)
    if any(type(v) is not int or v < 0 for v in vals) or t1<=t or full>some or full1>some1:
        return ["unknown","invalid"]
    s,f=some1-some,full1-full
    if not 0<=f<=s<=t1-t:
        return ["unknown","inconsistent_delta"]
    return ["known",str(Fraction(s,t1-t)),str(Fraction(f,t1-t))]

def report():
    def need(ok, label):
        if not ok:
            raise ValueError(label)
    parallel=[(3,3),(3,3),(3,0),(0,0)]
    separate=[(3,1),(3,1),(3,2),(3,2)]
    mixed=[(1,1),(3,1),(3,3),(0,0)]
    result={k:totals(p) for k,p in (("parallel",parallel),("separate",separate),("mixed",mixed))}
    need(result=={"parallel":[20,20,40],"separate":[40,0,40],"mixed":[30,20,40]},"manual")
    a=("memory/A@1",100,20,10)
    b=("memory/A@1",140,40,25)
    z=("memory/A@1",140,20,10)
    tests=[(a,b,["known","1/2","3/8"]),(a,z,["known","0","0"]),
           (a,None,["unknown","missing"]),(a,("memory/B@1",140,40,25),["unknown","identity"]),
           (a,("memory/A@2",140,40,25),["unknown","identity"]),(a,("memory/A@1",100,40,25),["unknown","invalid"]),
           (a,("memory/A@1",140,15,10),["unknown","inconsistent_delta"]),
           (a,("memory/A@1",140,30,25),["unknown","inconsistent_delta"]),
           (a,("memory/A@1",140,65,25),["unknown","inconsistent_delta"]),
           (a,("memory/A@1",140,45,5),["unknown","inconsistent_delta"]),
           (a,("memory/A@1",140,45,50),["unknown","invalid"])]
    for x,y,expect in tests:
        need(delta(x,y)==expect,"endpoint policy")
    cases=[(0,0),(1,0),(1,1),(2,0),(2,2),(3,0),(3,1),(3,2),(3,3)]
    fullset={2,4,8}; someset={2,4,6,7,8}
    n=0
    for idx in product(range(len(cases)),repeat=4):
        s,f,_=totals([cases[i] for i in idx])
        need((s,f)==(10*sum(i in someset for i in idx),10*sum(i in fullset for i in idx)),"grid")
        n+=1
    return {"timelines":[result["parallel"],result["separate"],result["mixed"]],
            "interval":delta(a,b),"zero":delta(a,z),"endpoint_cases":len(tests),"grids":n}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
