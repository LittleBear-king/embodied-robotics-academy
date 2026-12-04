"""Synthetic board-marking exercise. No actual action, controller or real system."""
from argparse import ArgumentParser
from itertools import groupby
import json
from pathlib import Path

P="FFFFFB"
Q="FFFF"
R="FFBFF"
# Sparse deterministic symbol semantics, not motion/physics.
DELTA={"F":1,"B":-1,"J":2}

def packets(words, packing):
    if packing=="single":
        return list(words)
    if packing=="pair_run":
        result=[]
        for _,group in groupby(words):
            chars="".join(group)
            result.extend(chars[i:i+2] for i in range(0,len(chars),2))
        return result
    raise ValueError("unknown wrapper")

def card(plan, packing, *, target=4, deadline=10, forbidden=(), dispatch=2, visible="all"):
    chunks=packets(plan,packing)
    state=0
    trail=[]
    checkpoints=[]
    for p in chunks:
        for char in p:
            state+=DELTA[char]
            trail.append(state)
            if visible=="all":
                checkpoints.append(len(trail))
        if visible=="boundary_only":
            checkpoints.append(len(trail))
    blocked=[i+1 for i,x in enumerate(trail) if x in forbidden]
    elapsed=None if dispatch is None else len(plan)+len(chunks)*dispatch
    reason=("endpoint" if state!=target else "intermediate" if blocked else
            "deadline" if len(plan)>deadline or (elapsed is not None and elapsed>deadline) else
            "unknown_time" if elapsed is None else "none")
    outcome=("pass" if reason=="none" else "unknown" if reason=="unknown_time" else "fail")
    return {"outcome":outcome,"reason":reason,"packets":chunks,"dispatches":len(chunks),
            "source_ticks":len(plan),"trace":trail,"final":state,"elapsed":elapsed,
            "seen_source_ticks":checkpoints,"blocked_ticks":blocked}

def reachable(steps,max_decisions):
    current={0}
    union={0}
    for _ in range(max_decisions):
        current={x+d for x in current for d in steps}
        union |= current
    return sorted(union)

def contrast(matrix):
    a,b,c,d=[matrix[k]["elapsed"] for k in ("P_single","P_pair","Q_single","Q_pair")]
    return {"matched_policy_at_single":c-a,"matched_policy_at_pair":d-b,
            "matched_wrapper_for_P":b-a,"matched_wrapper_for_Q":d-c,
            "diagonal":d-a,"interaction":(d-c)-(b-a)}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",required=True,type=Path)
    a=p.parse_args()
    matrix={f"{name}_{key}":card(plan,style) for name,plan in (("P",P),("Q",Q))
            for key,style in (("single","single"),("pair","pair_run"))}
    report={"scope":"abstract_paper_marks_only","matrix":matrix,"contrasts":contrast(matrix),
            "counterexamples":{
                "border_exact":card(Q,"pair_run",deadline=8),
                "forbidden_middle_hidden":card(Q,"pair_run",forbidden=(3,),visible="boundary_only"),
                "opaque_packet":card(Q,"pair_run",visible="boundary_only"),
                "new_word":card("JJ","single"),
                "unknown_dispatch":card(Q,"pair_run",dispatch=None),
                "known_miss_without_dispatch":card(Q,"pair_run",deadline=3,dispatch=None),
                "two_disjoint_runs":card(R,"pair_run",target=3),
            },
            "reachable_at_most_two":{
                "unit_steps":reachable((-1,1),2),"even_steps":reachable((-2,2),2),
                "zero_step_included":True,
            },
            "new_word_is_fair_policy_comparison":False}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
