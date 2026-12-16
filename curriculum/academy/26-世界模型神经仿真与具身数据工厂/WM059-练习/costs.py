from fractions import Fraction
import numpy as np

# Two simulated acquisition groups. Each spent 60 minutes, including failures.
# Columns are stratum, minutes, classification; no real acquisition.
GROUPS={
    "A":[("easy",10,"keep_success"),("easy",10,"keep_success"),
         ("easy",10,"keep_success"),("easy",10,"keep_failure"),
         ("easy",10,"corrupt"),("hard",10,"misalign")],
    "B":[("easy",10,"keep_success"),("easy",10,"misalign"),
         ("hard",10,"keep_success"),("hard",10,"keep_failure"),
         ("hard",10,"corrupt"),("hard",10,"scope")],
}
TYPES=("keep_success","keep_failure","corrupt","misalign","scope")
STRATA=("easy","hard")
PAPER={
    "A":(60,6,4,(5,1),(4,0),(3,1,1,1,0)),
    "B":(60,6,3,(2,4),(1,2),(2,1,1,1,1)),
}

def need(ok,e):
    if not ok: raise RuntimeError(e)

def manual(rows):
    use=[r for r in rows if r[2] in TYPES[:2]]
    return (sum(r[1] for r in rows),len(rows),len(use),
            tuple(sum(r[0]==s for r in rows) for s in STRATA),
            tuple(sum(r[0]==s for r in use) for s in STRATA),
            tuple(sum(r[2]==t for r in rows) for t in TYPES))

def numerical(rows):
    stratum=np.asarray([STRATA.index(r[0]) for r in rows])
    minutes=np.asarray([r[1] for r in rows])
    kinds=np.asarray([TYPES.index(r[2]) for r in rows])
    used=kinds<2
    return (int(minutes.sum()),len(rows),int(used.sum()),
            tuple(np.bincount(stratum,minlength=2).tolist()),
            tuple(np.bincount(stratum[used],minlength=2).tolist()),
            tuple(np.bincount(kinds,minlength=len(TYPES)).tolist()))

def ratio(a,b):
    return Fraction(a,b) if b else None

def main():
    for g,rows in GROUPS.items():
        n=manual(rows)
        need(n==numerical(rows)==PAPER[g],"hand-vs-numerical")
        minutes, attempts, kept, totals, eligible, reasons=n
        strata_cost=tuple(ratio(sum(r[1] for r in rows if r[0]==s),eligible[j])
                          for j,s in enumerate(STRATA))
        print(g,"minutes=",minutes,"kept/attempts=",str(ratio(kept,attempts)),
              "minutes_per_usable=",str(ratio(minutes,kept)),
              "eligible_easy_hard=",eligible,
              "stratum_cost=",tuple(str(x) for x in strata_cost),
              "class_counts=",reasons)
    need(PAPER["A"][0]==PAPER["B"][0] and PAPER["A"][2]>PAPER["B"][2],"raw/usable contrast")
    need(PAPER["A"][4][1]==0 and PAPER["B"][4][1]>0 and ratio(10,0) is None,"coverage contrast")
    print("next=repair_A_alignment_then_sample_hard; B_scope_excluded; no throughput forecast")
    print("finite synthetic ledger only")
if __name__=="__main__":
    main()
