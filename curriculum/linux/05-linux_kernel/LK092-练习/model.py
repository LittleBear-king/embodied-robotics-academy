"""Audit artificial artifact recipes. No executable files or environment access."""
import json
from hashlib import sha256
from pathlib import Path


def word(x):
    return type(x) is str and bool(x)


def listset(x):
    return type(x) is list and all(word(a) for a in x) and len(set(x))==len(x)


def valid_digest(x):
    return word(x) and len(x)==64 and all(c in "0123456789abcdef" for c in x)


def closure(roots,graph):
    if (not listset(roots) or not roots or not isinstance(graph,dict)
            or any(not word(k) or not listset(v) for k,v in graph.items())):
        raise ValueError("paper graph shape")
    active=set()
    done=set()
    issues=set()

    def visit(k):
        if k in active:
            issues.add(("cycle",k))
        elif k not in done:
            if k not in graph:
                issues.add(("undeclared",k))
                return
            active.add(k)
            for dep in graph[k]:
                visit(dep)
            active.remove(k)
            done.add(k)

    for r in roots:
        visit(r)
    return done,sorted(issues)


def audit(recipe,bundle,target):
    i=recipe["identity"]; e=recipe["environment"]; pinned=recipe["pinned"]; needs=recipe["requires"]
    if (type(i) is not list or len(i)!=4 or not all(word(x) for x in i)
            or not word(e) or type(pinned) is not dict or not all(valid_digest(x) for x in pinned.values())
            or type(needs) is not dict or set(needs)!={"arch","abi","loader"} or not all(word(x) for x in needs.values())):
        raise ValueError("paper recipe shape")
    needed,issues=closure(recipe["roots"],recipe["graph"])
    if issues:
        return ("graph",sorted(needed),issues)
    if set(pinned)!=needed:
        return ("pinned-scope",sorted(needed),None)
    if bundle["identity"]!=i or bundle["environment"]!=e:
        return ("bundle-identity",sorted(needed),None)
    supplied=bundle["attachments"]
    if type(supplied) is not dict or supplied.keys()!=needed:
        return ("bundle-scope",sorted(needed),None)
    defects=[]
    for k in sorted(needed):
        item=supplied[k]
        if type(item["text"]) is not str or not valid_digest(item["digest"]):
            raise ValueError("synthetic content")
        received=sha256(item["text"].encode("utf-8")).hexdigest()
        if received!=item["digest"]:
            defects.append((k,"integrity"))
        if item["digest"]!=pinned[k]:
            defects.append((k,"changed-pin"))
    if defects:
        return ("artifact",sorted(needed),defects)
    if target is None or target["witness"] is not True:
        return ("target-unproved",sorted(needed),None)
    if target["environment"]!=e:
        return ("target-identity",sorted(needed),None)
    provides=target["provides"]
    delta=sorted(k for k,v in needs.items() if provides.get(k)!=v)
    if delta:
        return ("target-mismatch",sorted(needed),delta)
    return ("paper-ready",sorted(needed),[])


def main():
    print(json.dumps(audit(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
