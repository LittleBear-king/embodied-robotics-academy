from itertools import product
from collections import deque

import numpy as np


def searches(n,edges):
    adjacency = [[] for _ in range(n)]
    for u,v in edges:
        adjacency[u].append(v)
    out = []
    for u in range(n):
        visited = {u}
        stack = [u]
        while stack:
            for v in adjacency[stack.pop()]:
                if v not in visited:
                    visited.add(v)
                    stack.append(v)
        out.append(visited)
    return tuple(frozenset(row) for row in out)


def closure(n,edges):
    r = np.eye(n,dtype=bool)
    for u,v in edges:
        r[u,v] = True
    for k in range(n):
        r |= r[:, k:k+1] & r[k:k+1, :]
    return tuple(frozenset(np.flatnonzero(row).tolist()) for row in r)


def groups(reach):
    taken = set()
    parts = []
    for u,row in enumerate(reach):
        if u in taken:
            continue
        group = tuple(sorted(v for v in row if u in reach[v]))
        parts.append(group)
        taken.update(group)
    return tuple(parts)


def condensed(parts,edges):
    of = {v:k for k,part in enumerate(parts) for v in part}
    return {(of[u],of[v]) for u,v in edges if of[u]!=of[v]},of


def dag(n,edges):
    indegree = [0]*n
    adjacency = [[] for _ in range(n)]
    for i,j in edges:
        indegree[j] += 1
        adjacency[i].append(j)
    queue = deque(i for i in range(n) if not indegree[i])
    count = 0
    while queue:
        i = queue.popleft()
        count += 1
        for j in adjacency[i]:
            indegree[j] -= 1
            if not indegree[j]:
                queue.append(j)
    return count == n


def need(ok,name):
    if not ok:
        raise RuntimeError(name)


def review(n,edges):
    r = searches(n,edges)
    need(r==closure(n,edges), "closure")
    parts = groups(r)
    arcs,of = condensed(parts,edges)
    need(dag(len(parts),arcs), "condensation must be acyclic")
    rc = searches(len(parts),arcs)
    for u,v in product(range(n),repeat=2):
        need((v in r[u] and u in r[v]) == (of[u]==of[v]),"partition")
        need((v in r[u]) == (of[v] in rc[of[u]]), "condensed reachability")
    for u in range(n):
        via = any(i==u and u in r[j] for i,j in edges)
        need(via == (len(parts[of[u]])>1 or (u,u) in edges), "positive return")
    return r,parts,arcs,of


def main():
    all_edges = tuple(product(range(3),repeat=2))
    count = 0
    for bits in product((0,1),repeat=len(all_edges)):
        review(3,tuple(edge for b,edge in zip(bits,all_edges) if b))
        count += 1
    edges = ((0,1),(1,0),(1,2),(2,3),(3,4),(4,2),(4,5))
    r,p,a,_ = review(7,edges)
    need(p == ((0,1),(2,3,4),(5,),(6,)) and a == {(0,1),(1,2)}, "main partition")
    need(5 in r[0] and 0 not in r[5] and r[6]=={6}, "direction and isolate")
    need(review(7,edges+((5,5),))[1] == p, "self loop structure")
    need(review(7,edges+((5,0),))[1] == ((0,1,2,3,4,5),(6,)), "merge")
    original = review(4,((0,1),(2,3)))[0]
    wrong = review(3,((0,1),(1,2)))[0]
    need(3 not in original[0] and 2 in wrong[0], "false quotient route")
    print(f"paper only: {count} directed graphs and 5 fixed controls")
    print("stack and NumPy closure, SCC quotient, positive return agree")


if __name__ == "__main__":
    main()
