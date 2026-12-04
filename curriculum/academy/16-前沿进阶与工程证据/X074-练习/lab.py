"""Offline toy role audit and exact selection-bias enumeration."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

# Fixed single split. A=fit, B=selection, C=final, D=partition not registered.
ROLES={"A":"fit","B":"selection","C":"final"}
# name, declared activity, actual input groups, input artifacts
NODES=(
    ("normalizer","fit",("A",),()),
    ("candidates","fit",("A",),("normalizer",)),
    ("winner","select",("B",),("candidates",)),
)
CARDS={
    "clean":(NODES,("C",),"winner"),
    "selection_fit":((("normalizer","fit",("A","B"),()),)+NODES[1:],("C",),"winner"),
    "test_fit_indirect":((("normalizer","fit",("A","C"),()),)+NODES[1:],("C",),"winner"),
    "test_selected":(NODES[:2]+(("winner","select",("B","C"),("candidates",)),),("C",),"winner"),
    "score_same_selection":(NODES,("B",),"winner"),
    "score_trained_on":(NODES,("A",),"winner"),
    "unknown_dependency":(NODES[:2]+(("winner","select",("B",),("candidates","manual_note")),),("C",),"winner"),
    "failure_with_unknown":(NODES[:2]+(("winner","select",("B","C"),("candidates","manual_note")),),("C",),"winner"),
    "orphan_historical_artifact":(NODES+(("orphan","fit",("C",),()),),("C",),"winner"),
    "selection_as_fit_input":(NODES+(("preselection_fit","fit",("A",),("winner",)),),("C",),"preselection_fit"),
    "unknown_group":(NODES[:2]+(("winner","select",("B","D"),("candidates",)),),("C",),"winner"),
}
ACCEPTS={"fit":{"fit"},"select":{"fit","selection"}}

def audit(spec):
    nodes,score,root=spec
    by={i:(k,reads,deps) for i,k,reads,deps in nodes}
    if len(by)!=len(nodes):
        return {"status":"invalid","reason":"duplicate_artifact"}
    seen,gaps,violations,groups=set(),set(),set(),set()
    def walk(i,path=()):
        if i in path:
            raise ValueError("dependency_cycle")
        if i in seen:
            return
        if i not in by:
            gaps.add("artifact:"+i)
            return
        stage,reads,deps=by[i]
        if stage not in ACCEPTS:
            raise ValueError("unrecognized_stage")
        for g in reads:
            groups.add(g)
            if g not in ROLES:
                gaps.add("group:"+g)
            elif ROLES[g] not in ACCEPTS[stage]:
                violations.add(f"forbidden_read:{i}:{g}")
        for child in deps:
            if stage=="fit" and by.get(child,(None,))[0]=="select":
                violations.add(f"role_backflow:{i}:{child}")
            walk(child,path+(i,))
        seen.add(i)
    try:
        walk(root)
    except ValueError as exc:
        return {"status":"invalid","reason":str(exc)}
    for g in score:
        if g not in ROLES:
            gaps.add("score_group:"+g)
        elif ROLES[g]!="final":
            violations.add("not_final_score:"+g)
        if g in groups:
            violations.add("score_already_consumed:"+g)
    status="rejected" if violations else "unknown" if gaps else "pass_on_manifest"
    return {"status":status,"used_artifacts":sorted(seen),"development_reads":sorted(groups),
            "violations":sorted(violations),"gaps":sorted(gaps)}

def enumerate_selection(mode):
    # One paired draw has two predeclared candidate scores, each out of two.
    samples=list(product(range(2),repeat=2 if mode!="independent_candidates" else 4))
    wins=[0,0,0]
    fresh_sum=0
    fresh_pairs=list(product(range(2),repeat=4))
    for bits in samples:
        a=sum(bits[:2])
        b=(sum(bits[2:]) if mode=="independent_candidates" else a if mode=="identical_candidates" else 2-a)
        chosen=0 if a>=b else 1
        wins[max(a,b)]+=1
        for f in fresh_pairs:
            fresh_sum+=sum(f[2*chosen:2*chosen+2])
    selection=Fraction(wins[1]+2*wins[2],2*len(samples))
    fresh=Fraction(fresh_sum,2*len(samples)*len(fresh_pairs))
    return {"selection_worlds":len(samples),"winning_correct_histogram":wins,
            "selection_rate":str(selection),"fresh_rate":str(fresh),
            "selection_minus_fresh":str(selection-fresh)}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    report={"scope":"synthetic_only","cards":{k:audit(v) for k,v in CARDS.items()},
            "exact":{k:enumerate_selection(k) for k in
                     ("independent_candidates","identical_candidates","complementary_candidates")}}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
