"""Pure synthetic acceptance evidence, no external assets or live interfaces."""
import copy,hashlib,json,sys
from pathlib import Path

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def fixtures():
    source=dict(scope=["A","front","skin1","cal1"], fixed_setup=True, reference=True,
          attach="confirmed", feature="side-depth", eye=["open","closed","open"],
          eye_evidence=[True,True,True], neutral=[1,4,3], end=[7,10,11], returned=[10,4,3],
          clocks=[[99,101],[110,114],[3,5]], ids=["rise-A","rise-A"],
          windows=[2,5,8,11], mask=[True,True,True], train=["C"], test=["A"])
    ref={"good": [source,digest(source)]}
    changes={
        "splice":dict(end_scope=["B","front","skin1","cal1"]),
        "setup":dict(fixed_setup=False), "reference":dict(reference=False),
        "attachment":dict(attach="candidate"), "front_only":dict(feature="front"),
        "timing":dict(clocks=[[99,101],[110,114],None]),
        "timing_budget":dict(clocks=[[99,101],[120,124],[3,5]]),
        "wrong_event":dict(ids=["rise-A","rise-B"]),
        "wrong_end":dict(end=[1,10,11]),
        "eye_occluded":dict(eye_evidence=[True,False,True]),
        "unlisted_baseline":dict(mask=[False,True,True]),
        "overlap":dict(train=["A","C"]),
        "performance_fail":dict(end=[7,10,14]),
        "tamper":dict(end=[7,10,12]),
    }
    for k,v in changes.items():
        src={**copy.deepcopy(source),**v}
        ref[k]=[src,digest(source if k=="tamper" else src)]
    return ref

def evaluate(r,h):
    reasons=[]
    def fail(ok,c):
        if not ok: reasons.append(c)
    hashed=digest(r)==h
    fail(hashed,"digest")
    fail(r["fixed_setup"],"setup")
    fail(r["reference"],"reference")
    fail(r["attach"]=="confirmed","attachment")
    fail(r["feature"]=="side-depth","depth")
    fail(r.get("end_scope",r["scope"])==r["scope"],"identity")
    a,b,c,e=r["windows"]
    n,x,z=r["neutral"],r["end"],r["returned"]
    fail(n[0]<a and b<c and x[0]==c-1 and c<e and z[0]==e-1,"windows")
    fail(all(r["mask"]),"frames")
    f,v,m=r["clocks"]
    timed=m is not None and r["ids"][0]==r["ids"][1]
    fail(timed,"time-evidence")
    delay=[v[0]+m[0]-f[1],v[1]+m[1]-f[0]] if timed else None
    fail(r["eye"]==["open","closed","open"] and all(r["eye_evidence"]),"eye")
    fail(not set(r["train"])&set(r["test"]),"split")
    blocked=bool(reasons)
    if not blocked:
        net=x[1]-n[1]; depth=x[2]-n[2]; residual=z[1]-n[1]
        metrics=dict(local=net,depth=depth,return_residual=residual,delay=delay)
        fail(net==6 and depth==8 and residual==0,"geometry-budget")
        fail(delay[0]>=0 and delay[1]<=20,"timing-budget")
    else:
        metrics=None
    return dict(status="accept" if not reasons else "withhold" if blocked else "fail",
                reasons=reasons, metrics=metrics,
                naive=[x[1]-n[1],x[2]-n[2],z[1]-n[1]])

def main():
    r=fixtures()
    t=json.dumps(dict(raw=r, report={k:evaluate(*v) for k,v in r.items()}),
                 sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(t,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
