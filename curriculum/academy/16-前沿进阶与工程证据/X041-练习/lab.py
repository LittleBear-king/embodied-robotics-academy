import argparse
from fractions import Fraction as F
import json
from pathlib import Path

SET=set("A1 A2 B1 B2 C1 C2 D1 D2".split())
VALUES=dict(zip(sorted(SET),(1,1,1,0,0,1,0,0)))
ROOM=dict(A="N",B="N",C="S",D="S")
LOCKED=set("C1 C2 D1 D2".split())

def station(k):
    return k[0]

def family(k):
    return "K" if k in ("C1","D1") else k

def assess(test,missing=()):
    train=SET-test
    groups={
      "station":station,
      "room":lambda k:ROOM[station(k)],
      "family":family,
    }
    shared={name:sorted({f(k) for k in train}&{f(k) for k in test})
            for name,f in groups.items()}
    observed=test-set(missing)
    s=sum(VALUES[k] for k in observed)
    return dict(train=sorted(train),test=sorted(test),shared=shared,
                fully_disjoint=not any(shared.values()),
                same_plan=test==LOCKED, missing=sorted(test-observed),
                observed_rate=str(F(s,len(observed))) if observed else None,
                planned_band=[str(F(s,len(test))),str(F(s+len(test-observed),len(test)))])

def transition(allow):
    seed={"test":sorted(LOCKED),"version":7}
    alternative=SET-LOCKED
    valid=assess(alternative)["fully_disjoint"]
    accepted=valid and allow
    fresh={"test":sorted(alternative),"version":8} if accepted else dict(seed)
    return dict(before=seed,requested=sorted(alternative),valid=valid,
                accepted=accepted,after=fresh)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    report=dict(split={
        "row":assess(set("A2 B2 C2 D2".split())),
        "station":assess(set("D1 D2".split())),
        "room":assess(LOCKED),
        "missing":assess(LOCKED,("C2",)),
        "moved":assess(LOCKED-{"C2"}),
    },transition={"positive":transition(True),"negative":transition(False)})
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
