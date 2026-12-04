import json
from pathlib import Path

def graph(model):
    ends = {r["id"]:r for r in model["ends"]}
    if len(ends) != len(model["ends"]):
        raise ValueError("duplicate endpoint")
    names = {(r["space"],r["label"]) for r in ends.values()}
    if len(names) != len(ends):
        raise ValueError("duplicate local label")
    edges = {key:set() for key in ends}
    used = set()
    for a,b in model["pairs"]:
        if a == b or a not in ends or b not in ends or a in used or b in used:
            raise ValueError("bad pair")
        used.update((a,b))
        edges[a].add(b)
        edges[b].add(a)
    attached = set()
    for ports in model["segments"]:
        if len(set(ports)) != len(ports) or any(p not in ends or p in attached for p in ports):
            raise ValueError("bad segment membership")
        if len({ends[p]["space"] for p in ports}) > 1:
            raise ValueError("segment ports span spaces")
        attached.update(ports)
        for p in ports:
            edges[p].update(set(ports)-{p})
    return ends,edges

def review(model, query):
    ends,edges = graph(model)
    scope_a,label_a,scope_b,label_b = query
    by_local = {(r["space"],r["label"]):key for key,r in ends.items()}
    src,dst=by_local.get((scope_a,label_a)),by_local.get((scope_b,label_b))
    if src is None or dst is None:
        return "unknown-endpoint", ()
    pending=[(src,)]
    visited={src}
    for path in pending:
        if path[-1] == dst:
            return "paper-path",path
        for key in sorted(edges[path[-1]]-visited):
            pending.append(path+(key,))
            visited.add(key)
    return "no-paper-path", ()

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    data=fixture()
    for name, req in data["queries"].items():
        print(name,*review(data,req))
