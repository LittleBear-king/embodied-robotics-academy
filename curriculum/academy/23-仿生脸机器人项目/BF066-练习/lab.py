"""Synthetic command-to-target witness ledger, no equipment or compiled models."""
from pathlib import Path
from fractions import Fraction as F
import json,sys

def fixtures():
    b=dict(scope="fixture-v1",asset="panel-A",request=[0,6],receipt=True,
           spool=[0,6],joint=[0,3],root=[10,14],body=[12,22],
           start_tick=10,end_tick=12,body_tick=12,body_source="independent",
           basis="common-translation")
    mods={"normal":{},"spool_only":{"joint":[0,0],"body":[12,16]},
          "joint_only":{"body":[12,16]},"wrong_direction":{"body":[12,10]},
          "too_small":{"body":[12,20]},"no_joint":{"joint":None},
          "no_body":{"body":None},"wrong_body":{"asset":"panel-B"},
          "wrong_epoch":{"scope":"fixture-v0"},"wrong_slot":{"body_tick":11},
          "derived_body":{"body_source":"command"},"world_wrong":{"basis":"unmapped"},
          "legitimate_zero":{"request":[0,0],"spool":[0,0],"joint":[0,0],"body":[12,16]},
          "reverse":{"request":[6,0],"spool":[6,0],"joint":[3,0],"body":[18,16]},
          "receipt_missing":{"receipt":False},"spool_unknown":{"spool":None}}
    return {k:{**b,**bmod} for k,bmod in mods.items()}

def evaluate(r):
    def diff(v): return None if v is None else v[1]-v[0]
    dc=diff(r["request"])
    s=diff(r["spool"]);q=diff(r["joint"])
    def unknown(why):return dict(state="unknown",reason=why,request=dc,spool=s,joint=q,body=None,model_residual=None)
    if not r["receipt"]:return unknown("receipt")
    if (r["scope"],r["asset"],r["basis"])!=("fixture-v1","panel-A","common-translation"):
        return unknown("identity")
    if r["body_tick"]!=r["end_tick"] or r["body_source"]!="independent":
        return unknown("body-qualification")
    if any(r[k] is None for k in ("spool","joint","body","root")):return unknown("missing")
    body=diff(r["body"])-diff(r["root"])
    residual=body-2*q
    if dc==s==q==body==0:
        state="stationary-control"
    elif dc and s and q==body==0:
        state="spool-only"
    elif dc and q and body==0:
        state="joint-no-target"
    elif F(s)==dc and 2*q==dc and body==dc:
        state="matched"
    else:
        state="disagree"
    return dict(state=state,reason=None,request=dc,spool=s,joint=q,body=body,model_residual=residual)

def main():
    r=fixtures()
    t=json.dumps(dict(raw=r,result={k:evaluate(v) for k,v in r.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir()
        (p/"report.json").write_text(t,encoding="utf8")
    else:raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":main()
