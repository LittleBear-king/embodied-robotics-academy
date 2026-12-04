"""Paper constructor dependencies, never executes a constructor."""
def qualify(nodes,edges,events):
    node_set=set(nodes)
    if (not nodes or len(node_set)!=len(nodes) or len(set(edges))!=len(edges)
        or any(a not in node_set or b not in node_set for a,b in edges)
        or len(set(events))!=len(events) or any(e not in node_set for e in events)):
        raise ValueError("invalid paper inventory")
    left=set(nodes)
    while left:
        free=left-{b for a,b in edges if a in left}
        if not free:
            return "cycle",()
        left-=free
    rank={e:i for i,e in enumerate(events)}
    broken=tuple((a,b) for a,b in edges if a in rank and b in rank
                 and rank[a]>=rank[b])
    if broken:
        return "order-conflict",broken
    missing=tuple(node for node in nodes if node not in rank)
    return ("missing" if missing else "fits"),missing
