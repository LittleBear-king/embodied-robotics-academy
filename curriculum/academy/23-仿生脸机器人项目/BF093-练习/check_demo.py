"""Separate manual oracle, no lab import."""
from fractions import Fraction
import json
import sys
from pathlib import Path

KNOWN=[
 ("nominal","PAPER_ACCEPT","3","1",["3","-1"],"0"),
 ("asymmetric","SHAPE_REJECT","3","1",["3","-1"],"1"),
 ("same_old_geometry","LIMIT_REJECT","0","2",["0","0"],"0"),
 ("origin_only","LIMIT_REJECT","3","2",["3","0"],"0"),
 ("slope_only","LIMIT_REJECT","0","1",["0","-1"],"0"),
 ("lower_edge","PAPER_ACCEPT","2","1",["2","-1"],"0"),
 ("upper_edge","PAPER_ACCEPT","4","1",["4","-1"],"0"),
 ("outside","LIMIT_REJECT","5","1",["5","-1"],"0"),
 ("half_residual","LIMIT_REJECT","3","3/2",["3","-1/2"],"1/2"),
]
KNOWN += [(name,state,None,None,None,None) for name,state in [
 ("obsolete_rule","RULE_SCOPE"),("wrong_asset","RULE_SCOPE"),
 ("reference_changed","UNKNOWN_INPUT"),("missing_interior","UNKNOWN_INPUT"),
 ("shifted_grid","UNKNOWN_INPUT")]]


def verify(r):
    if (r["contract"]!="BF093-synthetic-v1" or
        r["reference"]!={"asset":"paper-old","x":[-2,-1,0,1,2],"y":[-4,-2,0,2,4]} or
        r["policy"]!={"paper-old":[0,0,2,2],"paper-new":[2,4,1,1]}):
        raise ValueError("contract reference")
    keys=("case","state","neutral","slope","difference","max_residual")
    if [tuple(x[k] for k in keys) for x in r["cases"]]!=KNOWN:
        raise ValueError("fixed paper truth")
    for x in r["cases"][:9]:
        d=[abs(2*Fraction(y)-2*Fraction(x["neutral"])-2*u*Fraction(x["slope"])) for u,y in zip(x["x"],x["y"])]
        if max(d)!=2*Fraction(x["max_residual"]):
            raise ValueError("interior witness")
    print("BF093 PASS: 14 paper cards, scoped limits and separate shape checks")


if __name__=="__main__":
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(json.loads(p.read_text(encoding="utf-8")))
