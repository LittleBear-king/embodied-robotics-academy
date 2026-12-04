"""Lineage impact planner on synthetic objects; never deletes files."""
from collections import defaultdict,deque
import json

GRAPH={
 "raw_A":(), "raw_B":(), "raw_C":(),
 "text_A":("raw_A",), "text_B":("raw_B",),
 "qa_AB":("text_A","text_B"),
 "eval_C":("raw_C",), "index_AB":("text_A","text_B"),
 "manifest":("qa_AB","text_B"), "weights":("manifest",),
 "report":("weights","eval_C"), "export":("weights",),
}
def planner(graph,withdraw):
    if not withdraw or any(key not in graph for key in withdraw): raise ValueError("unknown/empty seed")
    graph={k:set(v) for k,v in graph.items()}
    reverse=defaultdict(set)
    for key,parents in graph.items():
        if any(p not in graph for p in parents): raise ValueError("unknown parent")
        for p in parents: reverse[p].add(key)
    degree={k:len(v) for k,v in graph.items()}
    q=deque(sorted(k for k in graph if degree[k]==0)); order=[]
    while q:
        u=q.popleft(); order.append(u)
        for v in sorted(reverse[u]):
            degree[v]-=1
            if not degree[v]: q.append(v)
    if len(order)!=len(graph): raise ValueError("cycle")
    q=deque(sorted(set(withdraw))); paths={k:[k] for k in q}
    while q:
        u=q.popleft()
        for v in sorted(reverse[u]):
            if v not in paths:
                paths[v]=paths[u]+[v]; q.append(v)
    return dict(impact=paths,unaffected=sorted(graph.keys()-paths.keys()),
                dependency_order=[k for k in order if k in paths])
if __name__=="__main__":
    print(json.dumps(planner(GRAPH,["raw_A"]),indent=2))
