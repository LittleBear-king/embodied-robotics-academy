from fractions import Fraction as F
from itertools import product


def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")


def propagation(nodes, edges, anchors):
    neighbors = {i: [] for i in nodes}
    for i,j,d in edges:
        neighbors[i].append((j,F(d)))
        neighbors[j].append((i,-F(d)))
    offsets, groups = {}, []
    for root in nodes:
        if root in offsets:
            continue
        offsets[root] = F(0)
        comp = [root]
        for i in comp:
            for j,d in neighbors[i]:
                if j not in offsets:
                    offsets[j] = offsets[i]+d
                    comp.append(j)
        groups.append(comp)
    if any(offsets[j]-offsets[i] != d for i,j,d in edges):
        return "edge_conflict", None, None
    free = 0
    absolute = {}
    for comp in groups:
        constants = {F(h)-offsets[i] for i,h in anchors if i in comp}
        if len(constants) > 1:
            return "anchor_conflict", None, None
        if constants:
            constant, = constants
            absolute.update((i,offsets[i]+constant) for i in comp)
        else:
            free += 1
    return "ok",free,absolute


def elimination(nodes, edges, anchors):
    cols = {i:j for j,i in enumerate(nodes)}
    n = len(nodes)
    rows = []
    for i,j,d in edges:
        row = [F(0)]*(n+1)
        row[cols[i]] -= 1
        row[cols[j]] += 1
        row[-1] = F(d)
        rows.append(row)
    for i,h in anchors:
        row = [F(0)]*(n+1)
        row[cols[i]] = F(1)
        row[-1] = F(h)
        rows.append(row)
    rank = 0
    for col in range(n):
        pivot = next((i for i in range(rank,len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[rank],rows[pivot] = rows[pivot],rows[rank]
        p = rows[rank][col]
        rows[rank] = [a/p for a in rows[rank]]
        for i in range(rank+1,len(rows)):
            k = rows[i][col]
            rows[i] = [a-k*b for a,b in zip(rows[i],rows[rank])]
        rank += 1
    if any(not any(row[:-1]) and row[-1] for row in rows):
        return False,None
    return True,n-rank


def anchor_interval(relative, constraints):
    lower = max(l-relative[i] for i,l,_ in constraints)
    upper = min(h-relative[i] for i,_,h in constraints)
    return None if lower > upper else (lower,upper)


def main():
    main_edges = (("A","B",2),("B","C",-1),("C","D",3),("A","D",4),("B","D",2))
    anchor = (("D",9),)
    expected = dict(zip("ABCD",(5,7,6,9)))
    check("named main result", propagation("ABCD",main_edges,anchor), ("ok",0,expected))
    check("root reversal matches fixed result", propagation("DCBA",main_edges,anchor), ("ok",0,expected))
    check("three groups including isolated card", propagation("ABCDEFG",main_edges+(("E","F",-2),),anchor),
          ("ok",2,expected))
    both = anchor+(("F",7),)
    check("second anchor leaves singleton freedom",
          propagation("ABCDEFG",main_edges+(("E","F",-2),),both),
          ("ok",1,expected | {"E":9,"F":7}))
    check("wrong redundant edge is rejected",
          propagation("ABCD",main_edges+(("A","D",5),),anchor)[0],"edge_conflict")
    check("wrong exact anchor is diagnosed",
          propagation("ABCD",main_edges,anchor+(("A",4),))[0],"anchor_conflict")
    check("nonzero self edge rejected", propagation("A",(("A","A",1),),())[0],"edge_conflict")
    check("zero self edge leaves freedom", propagation("A",(("A","A",0),),())[1],1)
    rel = dict(zip("ABCD",(0,2,1,4)))
    bands = (("A",4,6),("D",8,9))
    check("compatible interval", anchor_interval(rel,bands),(4,5))
    check("singleton interval", anchor_interval(rel,bands+(("C",6,7),)),(5,5))
    check("disjoint interval", anchor_interval(rel,bands+(("C",7,8),)),None)
    reversed_edges = tuple((j,i,-d) for i,j,d in main_edges)
    check("orientation representation", propagation("ABCD",reversed_edges,anchor)[2],expected)
    case_count = 0
    for u,v,w in product(range(-2,3),repeat=3):
        edges = (("A","B",u),("B","C",v),("A","C",w))
        for aps in ((),(("A",0),),(("A",0),("C",1))):
            status,free,_ = propagation("ABC",edges,aps)
            check("independent exact elimination", (status=="ok",free),
                  elimination("ABC",edges,aps))
            case_count += 1
    check("explicit grid size",case_count,375)
    print("HM048 offline paper anchor checks PASS")
    print(f"graph versus elimination cases={case_count}; fixed interval, independent groups and conflict witnesses PASS")


if __name__ == "__main__":
    main()
