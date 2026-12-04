from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import csv
import json
from pathlib import Path
import sys


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":")).encode("ascii")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def skin(rev, left, right):
    data = {"schema": "skin-demo-v1", "asset": "toy-mask", "revision": rev,
            "frame": "head-front-synthetic-v1", "unit": "synthetic-length",
            "mounts": {"left-pin": left, "right-pin": right, "center-guide": [0, 8]}}
    return {"manifest": data, "fingerprint": digest(data)}


V1 = skin("r1", [-20, 3], [20, 3])
V2 = skin("r2", [-23, 4], [23, 4])
IDS = ("asset", "revision", "frame", "unit")


def fit(package, assembly="jig-A", action="neutral-open-v1"):
    return {"schema":"cal-demo-v1", "calibration_id":"cal-" + package["manifest"]["revision"],
            "scope": {**{k:package["manifest"][k] for k in IDS},
                      "skin_fingerprint":package["fingerprint"],
                      "assembly":assembly, "action":action},
            "record":{"rest":0,"open":6}, "review":"synthetic-accepted"}


def target(package):
    return {**fit(package)["scope"], "schema":"target-demo-v1"}


def check(p, c, t):
    m = p.get("manifest", {})
    s = c.get("scope", {})
    if (m.get("schema"), c.get("schema"), t.get("schema")) != (
            "skin-demo-v1","cal-demo-v1","target-demo-v1"):
        return "wrong-schema"
    if any(not isinstance(x.get(k),str) or not x[k] for x in (m,s,t) for k in IDS):
        return "missing-identity"
    if p.get("fingerprint") != digest(m):
        return "manifest-fingerprint"
    mounts = m.get("mounts",{})
    if not isinstance(mounts,dict) or set(mounts)!={"left-pin","right-pin","center-guide"}:
        return "mount-roles"
    if any(not isinstance(v,list) or len(v)!=2 or any(type(n) is not int for n in v)
           for v in mounts.values()):
        return "mount-format"
    if not mounts["left-pin"][0]<0<mounts["right-pin"][0] or mounts["center-guide"][0]!=0:
        return "mount-orientation"
    if any(m[k]!=t[k] for k in IDS) or p["fingerprint"]!=t.get("skin_fingerprint"):
        return "target-identity"
    if any(s[k]!=t[k] for k in IDS):
        return "cal-identity"
    if s.get("skin_fingerprint")!=p["fingerprint"]:
        return "cal-fingerprint"
    if any(not isinstance(t.get(k),str) or not t[k] or s.get(k)!=t[k] for k in ("assembly","action")):
        return "cal-context"
    r = c.get("record",{})
    if (c.get("review")!="synthetic-accepted" or not isinstance(c.get("calibration_id"),str)
        or not c["calibration_id"] or not isinstance(r,dict) or set(r)!={"rest","open"}
        or any(type(v) is not int for v in r.values())):
        return "cal-record"
    return "eligible-offline-only"


def updated(obj, key, value):
    return {**obj,key:value}


def calibrate_scope(cal,key,value):
    return updated(cal,"scope",updated(cal["scope"],key,value))


def main():
    arg=ArgumentParser()
    arg.add_argument("--new-dir",type=Path)
    out=arg.parse_args().new_dir
    c1,c2=fit(V1),fit(V2)
    t1,t2=target(V1),target(V2)
    tampered=deepcopy(V2)
    tampered["manifest"]["mounts"]["left-pin"][0]=-24
    recomputed=updated(tampered,"fingerprint",digest(tampered["manifest"]))
    missing=deepcopy(V2)
    del missing["manifest"]["mounts"]["center-guide"]
    missing["fingerprint"]=digest(missing["manifest"])
    mirrored=skin("r2",[23,4],[-23,4])
    malformed=skin("r2",[-23],[23,4])
    variants=(
      ("approved-r1",V1,c1,t1,"eligible-offline-only"),
      ("approved-r2",V2,c2,t2,"eligible-offline-only"),
      ("old-calibration",V2,c1,t2,"cal-identity"),
      ("old-skin",V1,c2,t2,"target-identity"),
      ("old-bundle",V1,c1,t2,"target-identity"),
      ("relabelled-old-cal",V2,calibrate_scope(c1,"revision","r2"),t2,"cal-fingerprint"),
      ("current-cal-old-jig",V2,calibrate_scope(c2,"assembly","jig-B"),t2,"cal-context"),
      ("wrong-action",V2,calibrate_scope(c2,"action","other-action"),t2,"cal-context"),
      ("changed-geometry",tampered,c2,t2,"manifest-fingerprint"),
      ("rehashed-geometry",recomputed,fit(recomputed),t2,"target-identity"),
      ("missing-guide",missing,fit(missing),target(missing),"mount-roles"),
      ("mirrored-pins",mirrored,fit(mirrored),target(mirrored),"mount-orientation"),
      ("bad-pin-record",malformed,fit(malformed),target(malformed),"mount-format"),
      ("unknown-unit",V2,calibrate_scope(c2,"unit",""),t2,"missing-identity"),
      ("wrong-frame",V2,calibrate_scope(c2,"frame","mirrored-view"),t2,"cal-identity"),
      ("wrong-schema",V2,updated(c2,"schema","cal-demo-v0"),t2,"wrong-schema"),
      ("unreviewed-cal",V2,updated(c2,"review","pending"),t2,"cal-record"),
      ("incomplete-cal",V2,updated(c2,"record",{"rest":0}),t2,"cal-record"),
    )
    results=[]
    for name,p,c,t,expect in variants:
        seen=check(p,c,t)
        if seen!=expect:
            raise RuntimeError((name,expect,seen))
        results.append((name,p["manifest"]["revision"],c["calibration_id"],
                        t["revision"],seen,"false"))
    head=("case","skin_revision","calibration_id","target_revision","decision","loaded")
    if out is not None:
        out.mkdir()
        for name,data in (
            ("skin-r1.json",V1),("skin-r2.json",V2),("cal-r1.json",c1),
            ("cal-r2.json",c2),("target-r1.json",t1),("target-r2.json",t2),
        ):
            with (out/name).open("x",encoding="ascii") as dest:
                dest.write(json.dumps(data,sort_keys=True,indent=2)+"\n")
        with (out/"replay.csv").open("x",encoding="utf-8",newline="") as dest:
            csv.writer(dest,lineterminator="\n").writerows([head,*results])
    csv.writer(sys.stdout,lineterminator="\n").writerows([head,*results])


if __name__=="__main__":
    main()
