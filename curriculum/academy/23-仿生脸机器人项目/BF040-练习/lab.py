"""Paper-only calibration deliveries. No signature credentials, deployment or rollback I/O."""
import argparse
import csv
from dataclasses import dataclass, replace
from pathlib import Path

AXES=("chalk-L","chalk-R")
ARCHIVE={"paper-1":("rev-A","accepted"),"paper-old":("rev-B","accepted"),"paper-draft":("rev-A","pending")}

@dataclass(frozen=True)
class Pack:
    predecessor: str
    review: str
    scope: str
    axes: tuple
    attested: tuple
    signs: tuple

GOOD=Pack("paper-1","reviewed","rev-A",AXES,("current","current"),(1,-1))
CASES={
 "ready":GOOD,
 "untested":replace(GOOD,attested=("current","untested"),signs=(1,None)),
 "signed-untested":replace(GOOD,attested=("current","untested")),
 "old-witness":replace(GOOD,attested=("current","old")),
 "unsigned":replace(GOOD,review="pending"),
 "empty-pointer":replace(GOOD,predecessor=""),
 "same-package":replace(GOOD,predecessor="paper-2"),
 "wrong-rollback":replace(GOOD,predecessor="paper-old"),
 "draft-rollback":replace(GOOD,predecessor="paper-draft"),
 "odd-scope":replace(GOOD,scope="rev-B"),
 "duplicate-axis":replace(GOOD,axes=("chalk-L","chalk-L")),
 "wrong-sign":replace(GOOD,signs=(1,0)),
}

def gate(package):
    if package.scope!="rev-A" or package.axes!=AXES:
        return "scope-or-roster"
    if package.attested!=("current","current") or any(type(s) is not int or s not in (-1,1) for s in package.signs):
        return "direction-unverified"
    if package.review!="reviewed":
        return "review-pending"
    if ARCHIVE.get(package.predecessor)!=(package.scope,"accepted"):
        return "rollback-unqualified"
    return "paper-ready"

def serialize(items):
    return ";".join("" if i is None else str(i) for i in items)

def export(d):
    d.mkdir(exist_ok=False)
    source=[(case,"paper-2",p.predecessor,p.review,p.scope,*map(serialize,(p.axes,p.attested,p.signs))) for case,p in CASES.items()]
    summary=[]
    for case,p in CASES.items():
        state=gate(p)
        summary.append((case,state,p.review,p.predecessor,p.predecessor if state=="paper-ready" else "",
                        serialize(p.signs) if state=="paper-ready" else "",0))
    for name,header,rows in (
       ("archive",("name","scope","status"),((n,*v) for n,v in ARCHIVE.items())),
       ("package",("case","package","proposed_previous","signoff","scope","axes","direction_evidence","signs"),source),
       ("decision",("case","gate","signoff","proposed_previous","eligible_pointer","eligible_signs","effects"),summary),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF040: 12 fictional packages, no actuators or real signatures.")
