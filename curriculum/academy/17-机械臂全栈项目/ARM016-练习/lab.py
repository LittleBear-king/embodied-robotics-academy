"""Fictional Euler-Bernoulli and displacement ledger; no actual bench or loads."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

BEAM=dict(length=400,modulus=8000000,inertia=2,load=6)
A=dict(setup="paper-fixture-A",specimen="paper-beam-r1",frame="paper-tip-v1",
       load=6,load_ref="paper-tip",geometry="same-uniform-beam",relative_witness=True,
       monitor="paper-common-axis",gross=(F(15,2),F(17,2)),fixture=(F(0),F(0)))
B=dict(A,setup="paper-fixture-B",gross=(F(21,2),F(23,2)),fixture=(F(5,2),F(7,2)))

def s(state,**kw):
    return dict(state=state,**kw)

def baseline(b):
    return F(b["load"]*b["length"]**3,3*b["modulus"]*b["inertia"])

def interval(v):
    return (isinstance(v,(list,tuple)) and len(v)==2 and all(isinstance(a,F) for a in v) and v[0]<=v[1])

def audit(r,b=BEAM):
    if ((r["specimen"],r["frame"],r["load_ref"],r["geometry"])!=
        ("paper-beam-r1","paper-tip-v1","paper-tip","same-uniform-beam") or
        r["load"]!=b["load"] or r["setup"] not in ("paper-fixture-A","paper-fixture-B")):
        return s("CONTEXT_REJECT")
    if r["relative_witness"] is not True or r["monitor"]!="paper-common-axis" or r["fixture"] is None:
        return s("REFERENCE_UNKNOWN")
    raw,fix=r["gross"],r["fixture"]
    if not interval(raw) or not interval(fix):
        return s("READING_CONTRACT_REJECT")
    expected=baseline(b)
    lower,upper=raw[0]-fix[1],raw[1]-fix[0]
    residual=(lower-expected,upper-expected)
    if residual[0]>=-1 and residual[1]<=1:
        status="PAPER_COMPARABLE_WITHIN"
    elif residual[1]<-1 or residual[0]>1:
        status="PAPER_COMPARABLE_OUTSIDE"
    else:
        status="PAPER_BOUNDARY_UNCERTAIN"
    return s(status,beam_only=[str(lower),str(upper)],model=str(expected),
                      gap=list(map(str,residual)),capacity="NOT_CHECKED")

def report():
    return dict(contract="ARM016-paper-v1",hardware="NOT_RUN",cases={
      "fixture_A":audit(A),
      "fixture_B_corrected":audit(B),
      "fixture_B_without_monitor":audit(dict(B,fixture=None)),
      "B_apparent_match_unproven":audit(dict(B,gross=A["gross"],relative_witness=False,fixture=None)),
      "orthogonal_monitor":audit(dict(B,monitor="paper-different-axis")),
      "wrong_load_position":audit(dict(A,load_ref="paper-midpoint")),
      "different_object":audit(dict(A,specimen="paper-beam-r2")),
      "bad_reading_order":audit(dict(A,gross=(F(9),F(7)))),
      "fully_outside":audit(dict(A,gross=(F(10),F(11)))),
      "straddle":audit(dict(A,gross=(F(17,2),F(19,2)))),
    })

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
