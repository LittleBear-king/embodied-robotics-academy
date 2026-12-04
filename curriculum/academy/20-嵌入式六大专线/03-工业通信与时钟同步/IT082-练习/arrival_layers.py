from itertools import combinations, permutations, product

# Synthetic occurrences in a common interval coordinate; arrival is a different column.
def review(rows, dependencies):
    index = {name:(arrival,span) for name,arrival,span in rows}
    if len(index)!=len(rows) or any(span is not None and span[0]>span[1]
                                    for _,span in index.values()):
        return "INVALID", (), {}
    if any(a not in index or b not in index for a,b in dependencies):
        return "INVALID", (), {}
    groups = tuple((arrival,tuple(sorted(k for k,(v,_) in index.items() if v==arrival)))
                   for arrival in sorted({v for v,_ in index.values()}))
    edges=set(dependencies)
    for a,b in permutations(index,2):
        x,y=index[a][1],index[b][1]
        if x is not None and y is not None and x[1]<y[0]:
            edges.add((a,b))
    for k in index:
        edges |= {(i,j) for i in index for j in index if (i,k) in edges and (k,j) in edges}
    if any((i,i) in edges for i in index):
        return "CONFLICT",groups,{}
    order = {(a,b):"BEFORE" if (a,b) in edges else "AFTER" if (b,a) in edges else "UNKNOWN"
             for a,b in combinations(sorted(index),2)}
    return "OK",groups,order


def main():
    a=("A",20,(1,2))
    b=("B",20,(5,6))
    c=("C",22,(7,8))
    same=("B",20,(1,2))
    at=("B",20,(2,3))
    unknown=("B",20,None)
    t=(("A","B"),)
    fixed=[
        (review((a,b),()),("OK",((20,("A","B")),),{("A","B"):"BEFORE"})),
        (review((a,same),()),("OK",((20,("A","B")),),{("A","B"):"UNKNOWN"})),
        (review((a,at),()),("OK",((20,("A","B")),),{("A","B"):"UNKNOWN"})),
        (review((a,same),t),("OK",((20,("A","B")),),{("A","B"):"BEFORE"})),
        (review((a,unknown),t),("OK",((20,("A","B")),),{("A","B"):"BEFORE"})),
        (review((a,unknown),()),("OK",((20,("A","B")),),{("A","B"):"UNKNOWN"})),
        (review((a,b),(("B","A"),)),("CONFLICT",((20,("A","B")),),{})),
        (review((a,same),(("A","B"),("B","A"))),("CONFLICT",((20,("A","B")),),{})),
        (review((a,b,c),())[2][("A","C")],"BEFORE"),
        (review((a,unknown,("C",22,None)),(("A","B"),("B","C")))[2][("A","C")],"BEFORE"),
        (review((a,("B",19,(5,6))),())[2][("A","B")],"BEFORE"),
        (review((a,("B",21,(1,2))),())[2][("A","B")],"UNKNOWN"),
        (review((a,b),t),review((b,a),t)),
        (review((a,a),())[0],"INVALID"),
        (review((a,("B",20,(3,2))),())[0],"INVALID"),
        (review((a,b),(("A","D"),))[0],"INVALID"),
        (review((a,),(("A","A"),))[0],"CONFLICT"),
    ]
    for i,(got,want) in enumerate(fixed,1):
        if got!=want:
            raise AssertionError((i,got,want))
    grid=0
    names=("A","B","C")
    directed=list(permutations(names,2))
    orders=list(permutations(names))
    candidate=(None,(0,0),(0,1),(1,2),(2,2))
    for spans,bits in product(product(candidate,repeat=3),product((False,True),repeat=6)):
        bounds=dict(zip(names,spans))
        deps={edge for bit,edge in zip(bits,directed) if bit}
        def valid(order):
            for i,left in enumerate(order):
                for right in order[i+1:]:
                    if (right,left) in deps:
                        return False
                    l,r=bounds[left],bounds[right]
                    if l is not None and r is not None and r[1]<l[0]:
                        return False
            return True
        feasible=[p for p in orders if valid(p)]
        got,_,pairs=review([(k,20,v) for k,v in bounds.items()],deps)
        if not feasible:
            if (got,pairs)!=("CONFLICT",{}):
                raise AssertionError((spans,deps,got,pairs))
        else:
            truth={(x,y):{p.index(x)<p.index(y) for p in feasible}
                   for x,y in combinations(names,2)}
            expected={p:"BEFORE" if v=={True} else "AFTER" if v=={False} else "UNKNOWN"
                      for p,v in truth.items()}
            if got!="OK" or pairs!=expected:
                raise AssertionError((spans,deps,pairs,expected))
        grid+=1
    print("SYNTHETIC ONLY: merge of paper event records; no devices, traffic or live clocks")
    print(f"PASS: {len(fixed)} fixed cases; {grid} independent order contrasts")


if __name__=="__main__":
    main()
