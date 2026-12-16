"""Exact reachability on fictional classroom catalog references."""
from collections import deque
from itertools import product

NODES = tuple("ABCDEFG")
TARGET = frozenset("E")
KNOWN = frozenset(("AB","BE","CD","DC","FG"))
UNKNOWN = frozenset(("CE","GD"))


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def reverse_layers(nodes,edges,targets):
    if not targets or not targets <= set(nodes) or any(
        len(edge) != 2 or not set(edge) <= set(nodes) for edge in edges
    ):
        raise ValueError("invalid classroom registry or target")
    predecessors = {node: [] for node in nodes}
    for u,v in edges:
        predecessors[v].append(u)
    distance = {v:0 for v in targets}
    queue = deque(sorted(targets))
    while queue:
        v = queue.popleft()
        for u in sorted(predecessors[v]):
            if u not in distance:
                distance[u] = distance[v]+1
                queue.append(u)
    return distance


def by_simple_paths(start,edges,targets):
    def paths(prefix):
        if prefix[-1] in targets:
            yield len(prefix)-1
            return
        for u,v in edges:
            if u == prefix[-1] and v not in prefix:
                yield from paths(prefix+(v,))
    return min(paths((start,)),default=None)


def binary_graphs(edges):
    return (frozenset(edge for edge,marked in zip(edges,bits) if marked)
            for bits in product((0,1),repeat=len(edges)))


def boundary(nodes,known,unknown,targets):
    if known & unknown:
        raise ValueError("a paper edge cannot be both confirmed and unknown")
    return (reverse_layers(nodes,known,targets),
            reverse_layers(nodes,known|unknown,targets))


def main():
    confirmed,wide = boundary(NODES,KNOWN,UNKNOWN,TARGET)
    require(confirmed == {"A":2,"B":1,"E":0}, "confirmed catalog")
    require(wide == {"A":2,"B":1,"C":1,"D":2,"E":0,"F":4,"G":3}, "wide catalog")
    require(all("F" not in reverse_layers(NODES,KNOWN|part,TARGET)
                for part in binary_graphs(tuple(sorted(UNKNOWN))) if len(part) <= 1),
            "joint constraint, wide witness not allowed")
    require("C" in reverse_layers(NODES,KNOWN|{"CE"},TARGET), "known exit")
    require(by_simple_paths("F",KNOWN,frozenset(("E","G"))) == 1, "any target")
    closed = {"C","D"}
    require("C" in closed and not (TARGET & closed) and
            all(v in closed for u,v in KNOWN if u in closed), "closed set witness")

    for targets,known,unknown in ((frozenset(),KNOWN,UNKNOWN),
                                  (TARGET,KNOWN|{"EZ"},UNKNOWN),
                                  (TARGET,KNOWN,UNKNOWN|{"AB"})):
        try:
            boundary(NODES,known,unknown,targets)
        except ValueError:
            continue
        raise RuntimeError("accepted invalid classroom registry")

    three = tuple("ABC")
    possible = tuple(u+v for u,v in product(three,repeat=2) if u != v)
    maps = partial = 0
    for edges in binary_graphs(possible):
        for target in three:
            goals = {target}
            reverse = reverse_layers(three,edges,goals)
            require(all(reverse.get(s) == by_simple_paths(s,edges,goals) for s in three),
                    "reverse layers versus simple walks")
            maps += 1
    for labels in product((0,1,2),repeat=len(possible)):
        known = frozenset(x for x,l in zip(possible,labels) if l == 1)
        unknown = frozenset(x for x,l in zip(possible,labels) if l == 2)
        goals = {"C"}
        guaranteed,possible_map = boundary(three,known,unknown,goals)
        completions = [known|part for part in binary_graphs(tuple(sorted(unknown)))]
        for s in three:
            seen = [by_simple_paths(s,g,goals) is not None for g in completions]
            require((s in guaranteed,s in possible_map) == (all(seen),any(seen)),
                    "bounds versus independent completions")
        partial += 1
    print("PAPER confirmed=3 unknown=4 F_wide_distance=4 G_wide_distance=3")
    print(f"PASS distance_tables={maps} partial_catalogs={partial}")


if __name__ == "__main__":
    main()
