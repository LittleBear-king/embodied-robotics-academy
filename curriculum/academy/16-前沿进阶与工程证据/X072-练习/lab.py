"""Exact, offline enumeration over made-up object identities."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path

# label, role, possible canonical physical instances; None means incomplete domain.
CARDS = {
    "alias_same": ((("t","train","A"),("e","test","A")),(),()),
    "reused_mark": ((("t","train","A"),("e","test","B")),(),()),
    "mixed_worlds": ((("t","train","A"),("e","test","AC")),(),()),
    "unresolved_but_disjoint": ((("t","train","A"),("e","test","BC")),(),()),
    "separation_witness": ((("t","train","A"),("e","test","AB"),("n","reference","A")),(),(("e","n"),)),
    "forced_without_fixed_pair": ((("t1","train","A"),("t2","train","B"),("e","test","AB")),(),()),
    "same_object_bridge": ((("t","train","A"),("e","test","AB"),("n","reference","A")),(("e","n"),),()),
    "incompatible_evidence": ((("t","train","A"),("e","test","A"),("n","reference","A")),(),(("e","n"),)),
    "open_catalog": ((("t","train","A"),("e","test",None)),(),()),
    "duplicate_event_id": ((("x","train","A"),("x","test","B")),(),()),
}

def audit(rows, eq, ne):
    ids = [a for a, _, _ in rows]
    if len(set(ids)) != len(ids):
        return {"status":"invalid_manifest", "reason":"duplicate_event_id"}
    known = set(ids)
    if any(a not in known or b not in known for a,b in (*eq,*ne)):
        return {"status":"invalid_manifest", "reason":"unknown_constraint_endpoint"}
    missing = sorted(a for a,_,d in rows if d is None)
    if missing:
        return {"status":"unresolved_manifest", "missing_domains":missing}
    role = {a:r for a,r,_ in rows}
    worlds, yes, no = 0, [], []
    pair_union, pair_intersection = set(), None
    for vals in product(*(sorted(set(d)) for _,_,d in rows)):
        w = dict(zip(ids,vals))
        if any(w[a]!=w[b] for a,b in eq) or any(w[a]==w[b] for a,b in ne):
            continue
        worlds += 1
        pairs = {(a,b) for a in ids if role[a]=="train" for b in ids
                 if role[b]=="test" and w[a]==w[b]}
        pair_union |= pairs
        pair_intersection = pairs.copy() if pair_intersection is None else pair_intersection & pairs
        (yes if pairs else no).append(w)
    status = ("inconsistent" if not worlds else
              "mixed" if yes and no else "forced_overlap" if yes else "proved_disjoint")
    return {"status":status, "worlds":worlds, "overlap_worlds":len(yes),
            "disjoint_worlds":len(no), "possible_pairs":sorted(pair_union),
            "unavoidable_pairs":None if pair_intersection is None else sorted(pair_intersection),
            "example_overlap":yes[0] if yes else None,
            "example_disjoint":no[0] if no else None}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    report={"policy":"physical_instance_holdout", "scope":"synthetic_only",
            "cards":{k:audit(*v) for k,v in CARDS.items()}}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
