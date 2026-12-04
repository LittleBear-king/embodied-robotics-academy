"""Offline synthetic inventory exercise, no upload or asset reads."""
import copy,hashlib,json,sys
from pathlib import Path

def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def fixture():
    key=["run-A","front","skin-1","cal-1"]
    p={
        "baseline": "0\n",
        "sample":"4\n",
    }
    links={k:digest(v) for k,v in p.items()}
    m=dict(scope=key, baseline=dict(scope=key[:],ordinal=1,name="baseline"),
           sample=dict(scope=key[:],ordinal=4,name="sample"),
           process="delta/v1", calibration={"cal-1":["front","skin-1"]},
           permission=dict(state="approved",purpose="review-local",audience="classroom",
                           assets=dict(links)), links=links)
    result={"good":[m,p]}
    mods={
        "rehashed_wrong_view":lambda m,p:m["baseline"]["scope"].__setitem__(1,"side"),
        "wrong_skin":lambda m,p:m["baseline"]["scope"].__setitem__(2,"skin-2"),
        "wrong_run":lambda m,p:m["baseline"]["scope"].__setitem__(0,"run-B"),
        "wrong_cal":lambda m,p:m["baseline"]["scope"].__setitem__(3,"cal-2"),
        "bad_cal_registry":lambda m,p:m["calibration"].__setitem__("cal-1",["side","skin-1"]),
        "baseline_overlaps":lambda m,p:m["baseline"].__setitem__("ordinal",4),
        "tampered":lambda m,p:p.__setitem__("baseline","1\n"),
        "missing":lambda m,p:p.pop("baseline"),
        "extra":lambda m,p:p.__setitem__("unlisted","7\n"),
        "permission_unknown":lambda m,p:m["permission"].__setitem__("state","unknown"),
        "permission_revoked":lambda m,p:m["permission"].__setitem__("state","revoked"),
        "wrong_purpose":lambda m,p:m["permission"].__setitem__("purpose","collect"),
        "wrong_audience":lambda m,p:m["permission"].__setitem__("audience","other"),
        "wrong_docs":lambda m,p:m["permission"]["assets"].pop("baseline"),
        "new_bytes_old_permission":lambda m,p:(p.__setitem__("sample","5\n"),
                                             m["links"].__setitem__("sample",digest("5\n"))),
        "unknown_rule":lambda m,p:m.__setitem__("process","delta/v2"),
    }
    for k,f in mods.items():
        n,q=copy.deepcopy([m,p]);f(n,q); result[k]=[n,q]
    return result

def evaluate(m,p):
    integrity="valid" if {k:digest(v) for k,v in p.items()}==m["links"] else "unverified"
    scope=m["scope"]
    b,x=m["baseline"],m["sample"]
    identity=(b["scope"]==x["scope"]==scope and
              m["calibration"].get(scope[3])==scope[1:3] and
              b["ordinal"]<x["ordinal"] and b["name"]!=x["name"])
    permit=m["permission"]
    authorized=(permit["state"]=="approved" and
                (permit["purpose"],permit["audience"])==("review-local","classroom") and
                permit["assets"]==m["links"])
    delta=None
    if integrity=="valid" and identity and m["process"]=="delta/v1":
        delta=int(p[x["name"]])-int(p[b["name"]])
    return dict(integrity=integrity, identity=identity, delta=delta,
                rehearsal_eligible=delta is not None and authorized, transferred=False)

def main():
    raw=fixture()
    out=json.dumps(dict(raw=raw,result={k:evaluate(*v) for k,v in raw.items()}),
                   sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:
        print(out,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir()
        (p/"report.json").write_text(out,encoding="utf-8")
    else:
        raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":
    main()
