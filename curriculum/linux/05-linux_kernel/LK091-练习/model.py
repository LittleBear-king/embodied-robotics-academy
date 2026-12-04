"""Pure audit of artificial version/room cards, not a system inventory tool."""
from hashlib import sha256
import json
from pathlib import Path

FIELDS={"source","tool","config","arch","machine","cpus","memory","clock","workload","window"}
NUM={"cpus","memory","window"}


def word(x):
    return type(x) is str and bool(x)


def val(k,x):
    return (type(x) is int and x>0) if k in NUM else word(x)


def digest(x):
    return sha256(x.encode("utf-8")).hexdigest()


def is_digest(w):
    return word(w) and len(w)==64 and all(x in "0123456789abcdef" for x in w)


def audit(policy,baseline,candidate):
    freeze=policy["frozen"]; pins=policy["artifacts"]; change=policy["change"]
    ids=policy["identities"]
    if (type(freeze) is not dict or set(freeze)!=FIELDS
            or any(not val(k,v) for k,v in freeze.items())
            or not pins or any(not word(k) or not is_digest(v) for k,v in pins.items())
            or type(ids) is not list or len(ids)!=2 or not all(word(x) for x in ids)
            or len(set(ids))!=2):
        raise ValueError("paper policy")
    axis,value=change["axis"],change["value"]
    if axis not in ("cpus","memory") or not val(axis,value) or freeze[axis]==value:
        raise ValueError("demonstration requires exactly one changed resource axis")
    findings={}
    for j,(role,paper) in enumerate((("baseline",baseline),("candidate",candidate))):
        desired=dict(freeze)
        if j:
            desired[axis]=value
        check=[]
        if paper["identity"]!=ids[j]:
            check.append("identity")
        for name in ("plan","observed"):
            got=paper[name]
            if got is None:
                check.append(name+"-unproved")
            elif (type(got) is not dict or got.keys()!=desired.keys()
                  or any(not val(k,v) for k,v in got.items()) or got!=desired):
                check.append(name+"-drift")
        if paper["attested"] is not True:
            check.append("attestation")
        declared=paper["declared"]; content=paper["attachments"]
        if not all(type(x) is dict and set(x)==set(pins) for x in (declared,content)):
            check.append("artifact-scope")
        else:
            if any(not is_digest(x) for x in declared.values()) or any(type(x) is not str for x in content.values()):
                raise ValueError("paper attachments")
            if any(digest(content[k])!=declared[k] for k in pins):
                check.append("integrity")
            if declared!=pins:
                check.append("artifact-pin")
        findings[role]=check
    return ("paper-material-ready" if not any(findings.values()) else "needs-evidence",findings)


def main():
    print(json.dumps(audit(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
