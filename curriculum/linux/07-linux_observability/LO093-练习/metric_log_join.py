import argparse
from collections import Counter
from itertools import product

METRIC = dict(zip("abcdefgh", range(2,10)))
EXAMPLES = ("a","b","d","e","g","h")
EVENTS = [
    (1,"a",1,4,15),(1,"a",1,4,16),(2,"b",0,4,16),
    (3,"e",1,8,16),(4,"g",1,None,8),(5,"h",1,10,9),
]

def check(ok, why):
    if not ok:
        raise RuntimeError(why)

def gate(present, version, at):
    if not present:
        return "absent"
    if version != 1:
        return "version"
    if at is None:
        return "clock"
    return "matched" if 0<=at<10 else "window"

def view(rows):
    unique = {}
    for eid,key,version,at,observed in rows:
        core=(key,version,at)
        check(eid not in unique or unique[eid]==core,"conflicting observation")
        unique[eid]=core
    result = {}
    for ex in EXAMPLES:
        candidates = [(ver,t) for key,ver,t in unique.values() if key==ex]
        check(len(candidates)<=1,"ambiguous endpoint witness")
        result[ex]=gate(True,*candidates[0]) if candidates else gate(False,None,None)
    return len(unique),result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true",required=True)
    parser.parse_args()
    vals=list(METRIC.values())
    stats=(len(vals),sum(vals),sum(v>5 for v in vals),tuple(sum(v<=b for v in vals) for b in (4,7,9)))
    check(stats==(8,44,4,(3,6,8)),"metric ledger mismatch")
    n,joined=view(EVENTS)
    check(n==5 and joined==dict(zip(EXAMPLES,("matched","version","absent","matched","clock","window"))),
          "join results mismatch")
    alt=[(eid,key,ver,(None if key=="a" else 9 if key=="g" else t),o) for eid,key,ver,t,o in EVENTS]
    m,joined_alt=view(alt)
    pieces=[tuple(METRIC[k] for k,v in answer.items() if v=="matched") for answer in (joined,joined_alt)]
    check(m==n and pieces==[(2,6),(6,8)] and view(EVENTS[::-1])==(n,joined),"hidden composition")
    try:
        view([*EVENTS,(1,"a",1,5,16)])
    except RuntimeError as err:
        check(str(err)=="conflicting observation","wrong conflict result")
    else:
        raise RuntimeError("conflicting observation was accepted")
    grid=0
    for present,ver,t in product((False,True),(0,1),(None,-1,0,1,9,10,11)):
        blockers={
            "absent":not present,
            "version":ver!=1,
            "clock":t is None,
            "window":t not in set(range(10)),
        }
        check(gate(present,ver,t)==next((k for k,v in blockers.items() if v),"matched"),"gate reference")
        grid+=1
    check(grid==28 and Counter(joined.values())["matched"]==2,"test coverage mismatch")
    print(f"contract=LO093-v1 count=8 sum=44 late=4 buckets=3/6/8 exemplars=6 "
          f"log_observations=6 log_unique=5 linked=2 unresolved=4 "
          f"world_linked_late=1/2 gate_grid={grid} conflict_rejects=1")

if __name__=="__main__":
    main()

