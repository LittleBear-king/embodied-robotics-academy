from argparse import ArgumentParser
from copy import deepcopy
import csv
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

IDENT="toy-face-observation-1"
SCHEMA1="data-card-v1"
SCHEMA2="data-card-v2"
AUTH={"basis":"created-by-fixture","media":"synthetic-points-only",
      "allow":["offline-replay","classroom-review"],
      "deny":["real-device-control","person-analysis","performance-certification","upload-media"] }
SYMBOLS={"X":"head-right","Y":"head-up","Z":"head-forward",
         "u":"image-right","v":"image-down","time":"synthetic-reference-ms",
         "point":"upper-mid"}
LIMITS=["no-real-subjects","no-hardware-calibration","no-3d-reconstruction",
        "no-distortion-or-occlusion-model","no-actual-exposure-or-display-timing"]
CAM={"model":"toy-pinhole","focal_x":20,"focal_y":30,"principal_u":8,"principal_v":6,
     "center_head":[0,0,10],"forward_head":[0,0,-1],"coordinate_frame":"toy-head-v1",
     "length_unit":"synthetic-length","image_unit":"synthetic-image-unit",
     "projection":{"depth":"Cz-Z","u":"principal_u + focal_x * (X-Cx)/depth",
                   "v":"principal_v - focal_y * (Y-Cy)/depth",
                   "requires":"depth>0; identity right and vertical head axes"}}
TRACES=[{"time":0,"role":"upper-mid","xyz":[0,0,0]},
        {"time":20,"role":"upper-mid","xyz":[1,2,0]},
        {"time":40,"role":"upper-mid","xyz":[2,1,2]}]


def digest(o):
    return sha256(json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")).hexdigest()


def cards():
    common={"experiment":IDENT,"trace_sha256":digest(TRACES)}
    v1={**common,"schema":SCHEMA1,"camera":CAM,"symbols":SYMBOLS,
        "authorization":AUTH,"not_applicable":LIMITS}
    v2={**common,"schema":SCHEMA2,"observation":{"camera":CAM,"dictionary":SYMBOLS},
        "usage":{"authorization":AUTH,"not_applicable":LIMITS}}
    return deepcopy(v1),deepcopy(v2)


def adapt(c):
    if c.get("schema")==SCHEMA1:
        return {k:c.get(k) for k in ("camera","symbols","authorization","not_applicable")}
    if c.get("schema")==SCHEMA2:
        o,u=c.get("observation",{}),c.get("usage",{})
        return {"camera":o.get("camera"),"symbols":o.get("dictionary"),
                "authorization":u.get("authorization"),"not_applicable":u.get("not_applicable")}
    return None


def replay(c,data,request):
    normalized=adapt(c)
    if normalized is None:
        return "unknown-schema",(),None
    if c.get("experiment")!=IDENT:
        return "wrong-experiment",(),None
    if c.get("trace_sha256")!=digest(data) or c.get("trace_sha256")!=digest(TRACES):
        return "wrong-trace",(),None
    cam,symbols,auth,limits=(normalized[k] for k in (
        "camera","symbols","authorization","not_applicable"))
    if cam!=CAM:
        return "camera-contract",(),None
    if symbols!=SYMBOLS:
        return "symbol-contract",(),None
    if auth!=AUTH or set(auth["allow"]) & set(auth["deny"]):
        return "scope-contract",(),None
    if limits!=LIMITS:
        return "missing-limits",(),None
    if request in auth["deny"] or request not in auth["allow"]:
        return "request-outside-scope",(),None
    result=[]
    for r in data:
        x,y,z=(a-b for a,b in zip(r["xyz"],cam["center_head"]))
        depth=-z
        if depth<=0:
            return "invalid-depth",(),None
        u=cam["principal_u"]+Fraction(cam["focal_x"]*x,depth)
        v=cam["principal_v"]-Fraction(cam["focal_y"]*y,depth)
        result.append((r["time"],r["role"],u,v))
    return "replayed-offline",tuple(result),normalized


def mutate(value,*keys,new):
    target=out=deepcopy(value)
    for key in keys[:-1]:
        target=target[key]
    target[keys[-1]]=new
    return out


def main():
    p=ArgumentParser()
    opts=p.add_mutually_exclusive_group()
    opts.add_argument("--new-dir",type=Path)
    opts.add_argument("--recover-demo",choices=("v1","v2"))
    a=p.parse_args()
    if a.recover_demo:
        d=Path(__file__).resolve().parent/"demo"
        c=json.loads((d/f"card-{a.recover_demo}.json").read_text(encoding="ascii"))
        tr=json.loads((d/"trace.json").read_text(encoding="ascii"))
        state,coords,normalized=replay(c,tr,"offline-replay")
        doc={"source_schema":c.get("schema"),"status":state,"recovered":normalized,
             "predicted_points":[[t,k,str(u),str(v)] for t,k,u,v in coords]}
        sys.stdout.write(json.dumps(doc,sort_keys=True,indent=2)+"\n")
        return 0 if normalized is not None else 2
    v1,v2=cards()
    wrong=mutate(TRACES,1,"xyz",new=[1,-2,0])
    cases=(
      ("v1",v1,TRACES,"offline-replay","replayed-offline"),
      ("v2",v2,TRACES,"offline-replay","replayed-offline"),
      ("class-review",v2,TRACES,"classroom-review","replayed-offline"),
      ("unknown-v3",mutate(v2,"schema",new="data-card-v3"),TRACES,"offline-replay","unknown-schema"),
      ("copy-session",mutate(v2,"experiment",new="other"),TRACES,"offline-replay","wrong-experiment"),
      ("changed-trace",v2,wrong,"offline-replay","wrong-trace"),
      ("rebound-trace",mutate(v2,"trace_sha256",new=digest(wrong)),wrong,"offline-replay","wrong-trace"),
      ("missing-camera",mutate(v2,"observation","camera",new=None),TRACES,"offline-replay","camera-contract"),
      ("changed-focal",mutate(v2,"observation","camera","focal_y",new=20),TRACES,"offline-replay","camera-contract"),
      ("flip-v",mutate(v2,"observation","dictionary","v",new="image-up"),TRACES,"offline-replay","symbol-contract"),
      ("missing-scope",mutate(v2,"usage","authorization",new=None),TRACES,"offline-replay","scope-contract"),
      ("widen-scope",mutate(v2,"usage","authorization","allow",new=["offline-replay","person-analysis"]),
       TRACES,"offline-replay","scope-contract"),
      ("missing-limits",mutate(v2,"usage","not_applicable",new=[]),TRACES,"offline-replay","missing-limits"),
      ("request-control",v2,TRACES,"real-device-control","request-outside-scope"),
      ("request-upload",v2,TRACES,"upload-media","request-outside-scope"),
      ("unknown-purpose",v2,TRACES,"other-purpose","request-outside-scope"),
    )
    rows,projections=[],[]
    gold=((0,"upper-mid",8,6),(20,"upper-mid",10,0),(40,"upper-mid",13,Fraction(9,4)))
    for name,c,data,purpose,expected in cases:
        state,pred,card=replay(c,data,purpose)
        if state!=expected or (card is not None and pred!=gold):
            raise RuntimeError((name,state,pred))
        if state!="replayed-offline" and (pred or card is not None):
            raise RuntimeError("unexpected publication")
        rows.append((name,c["schema"],purpose,state,len(pred)))
        projections.extend((name,*x) for x in pred)
    header=("case","schema","purpose","status","published_points")
    if a.new_dir is not None:
        out=a.new_dir
        out.mkdir()
        for name,item in (("card-v1.json",v1),("card-v2.json",v2),("trace.json",TRACES),
                          ("expected-observations.json",gold)):
            doc=item if name!="expected-observations.json" else [[t,k,str(u),str(v)] for t,k,u,v in item]
            with (out/name).open("x",encoding="ascii") as f:
                f.write(json.dumps(doc,sort_keys=True,indent=2)+"\n")
        for name,h,data in (("checks.csv",header,rows),
                            ("projection.csv",("case","time_ms","role","u","v"),projections)):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*data])
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*rows])


if __name__=="__main__":
    sys.exit(main())
