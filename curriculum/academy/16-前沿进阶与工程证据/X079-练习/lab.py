"""Offline algebra over fictional benchmark applicability cards."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json
from pathlib import Path

FIELDS=("task","guidance","event","clock","budget")
# target weight and expected descriptor in five domains
BASE={
    "ordinary":(F(8,20),("regular","none","done","logical-v1","standard")),
    "stress":(F(5,20),("dense","none","done","logical-v1","standard")),
    "deadline":(F(3,20),("bursts","none","done","logical-v1","standard")),
    "assistance":(F(2,20),("recovery","none","done","logical-v1","standard")),
    "novel":(F(2,20),("new-symbol","none","done","logical-v1","standard")),
}
O=BASE["ordinary"][1]
S=BASE["stress"][1]
D=BASE["deadline"][1]
H=BASE["assistance"][1]
V=BASE["novel"][1]
# id, descriptors, common trial count and successes of A/B in the paper record
MAIN=(
    ("ordinary",O,20,(18,16)),
    ("stress",S,10,(6,8)),
    ("deadline",(*D[:2],"started",*D[3:]),10,(8,4)),
    ("assistance",(H[0],"hint",*H[2:]),10,(10,5)),
)
CARDS={
    "benchmark_as_published":(BASE,MAIN),
    "unknown_clock":(BASE,(MAIN[0],("stress",(*S[:3],None,S[4]),10,(6,8)),*MAIN[2:])),
    "compatible_slice_without_rate":(BASE,(MAIN[0],("stress",S,None,None),*MAIN[2:])),
    "complete_paper_bridge":(BASE,(*MAIN[:2],("deadline",D,10,(7,5)),
                                  ("assistance",H,10,(6,8)),("novel",V,10,(3,7)))),
    "renamed_narrow_target":({k:(F(1,2),BASE[k][1]) for k in ("ordinary","stress")},MAIN),
    "mismatch_and_gap":(BASE,(*MAIN[:2],("deadline",(*D[:2],"started",None,D[4]),10,(8,4)),MAIN[3])),
    "duplicate_slice":(BASE,(*MAIN,MAIN[0])),
}

def check_case(target,records):
    by={i:(vals,n,s) for i,vals,n,s in records}
    if len(by)!=len(records):
        return {"status":"invalid_manifest","reason":"duplicate_slice"}
    if sum(w for w,_ in target.values())!=1 or any(w<0 for w,_ in target.values()):
        return {"status":"invalid_manifest","reason":"target_weights"}
    compatible=supported=F(0)
    contributions=[F(0),F(0)]
    verdicts={}
    for k,(w,need) in target.items():
        if k not in by:
            verdicts[k]={"status":"out_of_support","weight":str(w)}
            continue
        got,n,success=by[k]
        missing=[f for f,g in zip(FIELDS,got) if g is None]
        different=[f for f,g,v in zip(FIELDS,got,need) if g is not None and g!=v]
        if different:
            status="mismatch"
        elif missing:
            status="unverified"
        else:
            compatible+=w
            if n is None or success is None:
                status="no_slice_rate"
            elif not (n>0 and len(success)==2 and all(0<=s<=n for s in success)):
                return {"status":"invalid_manifest","reason":"invalid_counts:"+k}
            else:
                status="supported_on_paper"
                supported+=w
                for j,v in enumerate(success):
                    contributions[j]+=w*F(v,n)
        verdicts[k]={"status":status,"weight":str(w),"missing":missing,"different":different}
    known_rows=[(n,s) for _,_,n,s in records if n is not None and s is not None]
    count=sum(n for n,_ in known_rows)
    raw=[str(F(sum(s[j] for _,s in known_rows),count)) for j in (0,1)] if count else None
    gap=1-supported
    delta=contributions[0]-contributions[1]
    return {"status":"scope_audit","slices":verdicts,
            "descriptor_compatible_mass":str(compatible),"numeric_support_mass":str(supported),
            "covered_target_conditional":None if not supported else [str(p/supported) for p in contributions],
            "target_conditional_bounds":[[str(p),str(p+gap)] for p in contributions],
            "difference_conditional_bounds":[str(delta-gap),str(delta+gap)],
            "without_transport_assumption":[["0","1"],["0","1"]],
            "source_mixed_observed_rows_only":raw,
            "excluded_source_only_labels":sorted(set(by)-set(target))}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    report={"scope":"fictional_paper_benchmark",
            "assumption":"conditional_bounds_assume_stable_slice_rates_for_supported_mass",
            "cards":{k:check_case(*v) for k,v in CARDS.items()}}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
