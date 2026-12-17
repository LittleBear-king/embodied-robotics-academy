"""Offline imaginary classroom handoff. A mark is only a checkbox."""
from itertools import product
from collections import Counter

# Evidence content, review source, paper identity, chronology, receipt mark.
DOMAINS=(("ok","missing","conflict"),
         ("independent","self","unknown"),
         ("match","mismatch","unknown"),
         ("ordered","early","unknown"),
         ("marked","blank"))
FAULTS=("conflict","self","mismatch","early")
GAPS=("missing","unknown","unknown","unknown")

def seq(e,r,v,t,m):
    for actual,invalid in ((e,"conflict"),(r,"self"),(v,"mismatch"),(t,"early")):
        if actual==invalid:
            return "blocked"
    for actual,expected in ((e,"ok"),(r,"independent"),(v,"match"),(t,"ordered")):
        if actual!=expected:
            return "pending-evidence"
    return "received" if m=="marked" else "pending-receipt"

# Per-slot symbols are classified independently of the sequential path.
MAPS=({"ok":0,"missing":1,"conflict":2},
      {"independent":0,"unknown":1,"self":2},
      {"match":0,"unknown":1,"mismatch":2},
      {"ordered":0,"unknown":1,"early":2})
TABLE={(2,"blank"):"blocked", (2,"marked"):"blocked",
       (1,"blank"):"pending-evidence",(1,"marked"):"pending-evidence",
       (0,"blank"):"pending-receipt",(0,"marked"):"received"}

def table(e,r,v,t,m):
    severity=max(lookup[x] for lookup,x in zip(MAPS,(e,r,v,t)))
    return TABLE[severity,m]

def main():
    tally=Counter()
    clean=("ok","independent","match","ordered")
    for row in product(*DOMAINS):
        a,b=seq(*row),table(*row)
        if a!=b:
            raise RuntimeError("independent route mismatch")
        tally[a]+=1
    expected={"blocked":130,"pending-evidence":30,
              "pending-receipt":1,"received":1}
    if tally!=expected:
        raise RuntimeError("finite tally mismatch")
    cases=[((*clean,"blank"),"pending-receipt"),((*clean,"marked"),"received"),
           (("missing","self","match","ordered","marked"),"blocked")]
    for values,outcome in [(FAULTS,"blocked"),(GAPS,"pending-evidence")]:
        for i,value in enumerate(values):
            row=clean[:i]+(value,)+clean[i+1:]
            cases.append(((*row,"marked"),outcome))
    if not all(seq(*row)==target and table(*row)==target for row,target in cases):
        raise RuntimeError("named case failed")
    print("finite combinations:",sum(tally.values()))
    print("tally:",sorted(tally.items()))
    print("targeted controls:",len(cases))


if __name__=="__main__":
    main()
