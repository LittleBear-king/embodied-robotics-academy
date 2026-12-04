import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def model():
    graph = {"A":"BD", "B":"C", "C":"", "D":"E", "E":"", "V":""}
    return {k: dict(edges=list(edges), content=k+" synthetic",
                    pin=sha(k+" synthetic"), rights={"internal":"allow",
                    "public":"notice" if k=="D" else "allow"}, notice=True)
            for k,edges in graph.items()} | {"V":dict(edges=[], rights={})}

def audit(records, purpose):
    seen=set()
    pending=["A"]
    tech=[]
    rights=[]
    while pending:
        key=pending.pop()
        if key in seen:
            continue
        seen.add(key)
        if key not in records:
            tech.append((key,"undeclared"))
            rights.append((key,"unknown_node"))
            continue
        item=records[key]
        pending.extend(item["edges"])
        if not item.get("pin"):
            tech.append((key,"missing_pin"))
        elif not isinstance(item.get("content"),str):
            tech.append((key,"no_content"))
        elif sha(item["content"]) != item["pin"]:
            tech.append((key,"digest_mismatch"))
        action=item["rights"].get(purpose)
        if action == "deny":
            rights.append((key,"denied"))
        elif action == "notice":
            if not item["notice"]:
                rights.append((key,"notice_missing"))
        elif action != "allow":
            rights.append((key,"unknown_purpose"))
    return dict(scope=sorted(seen), purpose=purpose, technical=sorted(tech),
                rights_on_declared=sorted(rights), eligible=not (tech or rights))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    out=p.parse_args().new_dir
    seed=model()
    cases={}
    cases["baseline"]=audit(seed,"public")
    m=deepcopy(seed); m["C"]["content"]+=" modified"
    cases["changed_bytes"]=audit(m,"public")
    m=deepcopy(seed); del m["B"]["pin"]
    cases["no_pin"]=audit(m,"public")
    m=deepcopy(seed); m["E"]["rights"]["public"]="deny"
    cases["restricted_public"]=audit(m,"public")
    cases["same_restriction_internal"]=audit(m,"internal")
    m=deepcopy(seed); del m["E"]["rights"]["public"]
    cases["unknown_public"]=audit(m,"public")
    m=deepcopy(seed); m["D"]["notice"]=False
    cases["missing_notice"]=audit(m,"public")
    m=deepcopy(seed); m["B"]["edges"].append("Q")
    cases["undeclared_edge"]=audit(m,"public")
    out.mkdir()
    (out/"report.json").write_text(json.dumps(cases,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
