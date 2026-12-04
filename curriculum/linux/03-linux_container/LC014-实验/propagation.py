import json
from pathlib import Path

def graph(model):
    mounts = {r["id"]: r for r in model}
    if len(mounts) != len(model):
        raise ValueError("duplicate object")
    links = {key: set() for key in mounts}
    parents = {}
    for key, node in mounts.items():
        peer, upstream = node["peer"], node["master_peer"]
        if node["kind"] in ("private", "unbindable") and (peer or upstream):
            raise ValueError("isolated object cannot have propagation links")
        if node["kind"] not in ("private","unbindable","linked"):
            raise ValueError("unknown kind")
        if node["kind"] == "linked" and not (peer or upstream):
            raise ValueError("linked object lacks relation")
        if upstream and (upstream == peer or not any(r["peer"] == upstream for r in model)):
            raise ValueError("invalid master group")
        if peer:
            if peer in parents and parents[peer] != upstream:
                raise ValueError("peer group disagrees on master")
            parents[peer] = upstream
        for other, candidate in mounts.items():
            if other != key and peer and peer in (candidate["peer"],candidate["master_peer"]):
                links[key].add(other)
    for peer in parents:
        chain = set()
        while peer:
            if peer in chain:
                raise ValueError("cycle in master groups")
            chain.add(peer)
            peer = parents[peer]
    return links

def recipients(model, origin):
    links = graph(model)
    if origin not in links:
        raise ValueError("unknown origin")
    seen, queue = set(), [origin]
    while queue:
        key = queue.pop()
        if key not in seen:
            seen.add(key)
            queue.extend(links[key] - seen)
    return tuple(sorted(seen))

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    data = fixture()
    for source in data["origins"]:
        print(source, *recipients(data["mounts"],source))
