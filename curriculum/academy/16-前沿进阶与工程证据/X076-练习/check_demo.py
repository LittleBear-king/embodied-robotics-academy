"""Fixed independent card answers (do not import the generator)."""
import json
from pathlib import Path
import sys

def need(test,reason):
    if not test:
        raise SystemExit(reason)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["scope"]=="abstract_paper_marks_only" and r["new_word_is_fair_policy_comparison"] is False,"scope")
fields=("outcome","reason","packets","dispatches","source_ticks","trace","final","elapsed","seen_source_ticks","blocked_ticks")
p=list(range(1,7))
q=list(range(1,5))
paths={"P_single":("fail","deadline",list("FFFFFB"),6,6,[1,2,3,4,5,4],4,18,p,[]),
       "P_pair":("fail","deadline",["FF","FF","F","B"],4,6,[1,2,3,4,5,4],4,14,p,[]),
       "Q_single":("fail","deadline",list("FFFF"),4,4,q,4,12,q,[]),
       "Q_pair":("pass","none",["FF","FF"],2,4,q,4,8,q,[])}
wrong={
    "border_exact":paths["Q_pair"],
    "forbidden_middle_hidden":("fail","intermediate",["FF","FF"],2,4,q,4,8,[2,4],[3]),
    "opaque_packet":("pass","none",["FF","FF"],2,4,q,4,8,[2,4],[]),
    "new_word":("pass","none",["J","J"],2,2,[2,4],4,6,[1,2],[]),
    "unknown_dispatch":("unknown","unknown_time",["FF","FF"],2,4,q,4,None,q,[]),
    "known_miss_without_dispatch":("fail","deadline",["FF","FF"],2,4,q,4,None,q,[]),
    "two_disjoint_runs":("fail","deadline",["FF","B","FF"],3,5,[1,2,1,2,3],3,11,[1,2,3,4,5],[]),
}
for group,m in (("matrix",paths),("counterexamples",wrong)):
    need(set(r[group])==set(m),group)
    for k,expected in m.items():
        need(tuple(r[group][k][v] for v in fields)==expected,k)
need(r["contrasts"]=={"matched_policy_at_single":-6,"matched_policy_at_pair":-6,
                       "matched_wrapper_for_P":-4,"matched_wrapper_for_Q":-4,"diagonal":-10,"interaction":0},"contrasts")
need(r["reachable_at_most_two"]=={"unit_steps":[-2,-1,0,1,2],"even_steps":[-4,-2,0,2,4],
                                  "zero_step_included":True},"reach")
print("independent pencil trace verified: four crossed cells, seven controls, two reach sets")
