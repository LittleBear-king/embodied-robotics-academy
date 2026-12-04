"""Manual paired result and finite independent fake-coin enumeration."""
from itertools import product
import json
from pathlib import Path
import sys

EXPECTED=dict(state="PAPER_COMPARABLE",by_order={
    "AB":dict(n=4,A=3,B=0,ties=1,mean_numeric_gap="1"),
    "BA":dict(n=4,A=1,B=3,ties=0,mean_numeric_gap="-3/4")},
    pooled=dict(n=8,A=4,B=3,ties=1,mean_numeric_gap="1/8"),
    first_preferred=6,second_preferred=1,all_planned=8,toy_exact_sign_probability="1")
FAILS={
    "unknown":("UNKNOWN_PAIR","R99"),"duplicate":("DUPLICATE_PAIR","R1"),
    "wrong_order":("ORDER_MISMATCH","R1"),"wrong_position":("POSITION_MISMATCH","R1"),
    "one_response":("PAIR_SIZE","R1"),"strength":("CONTEXT_MISMATCH","R1"),
    "duration":("CONTEXT_MISMATCH","R1"),"camera":("CONTEXT_MISMATCH","R1"),
    "bad_score":("SCORE_UNSUPPORTED","R1"),
}

def verify(r):
    if r["contract"]!="BF097-paper-v1" or sorted(r["planned"])!=[f"R{i}" for i in range(1,9)]:
        raise ValueError("wrong fixture")
    cs=r["results"]
    if set(cs)!=set(FAILS)|{"primary","missing_pair","arrival_reversed"}:
        raise ValueError("case inventory")
    if cs["primary"]!=EXPECTED or cs["arrival_reversed"]!=EXPECTED:
        raise ValueError("pair aggregates")
    if cs["missing_pair"]!=dict(state="INCOMPLETE_SCHEDULE",missing=["R8"]):
        raise ValueError("missing work")
    for k,(state,key) in FAILS.items():
        if cs[k]!=dict(state=state,key=key):
            raise ValueError(k)
    prefixes=list(product((0,1),repeat=7))
    if len(prefixes)!=128 or sum(sum(x)<=3 or sum(x)>=4 for x in prefixes)!=128:
        raise ValueError("sign enumeration")
    if sum(sum(x)==0 or sum(x)==7 for x in prefixes)!=2:
        raise ValueError("extreme sign enumeration")
    print("BF097 PASS: 12 paper cards; 128 independent sign enumerations; 1 preserved tie")


if __name__=="__main__":
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(json.loads(p.read_text(encoding="utf-8")))
