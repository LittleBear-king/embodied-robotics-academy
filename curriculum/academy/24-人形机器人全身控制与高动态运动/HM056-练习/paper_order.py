from itertools import permutations,product


def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")


def names(m,n):
    return tuple((s,k) for s,length in (("A",m),("B",n)) for k in range(1,length+1))


def chains(m,n):
    return {((s,k),(s,k+1)) for s,length in (("A",m),("B",n)) for k in range(1,length)}


def order(nodes,edges):
    left=set(nodes)
    seq=[]
    while left:
        ready=sorted(v for v in left if all(u not in left for u,w in edges if w==v))
        if not ready:
            return None
        v=ready[0]
        seq.append(v)
        left.remove(v)
    return seq


def transitive_reach(nodes,edges):
    pairs=set(edges)
    for k in nodes:
        additions={(i,j) for i,j in product(nodes,repeat=2) if (i,k) in pairs and (k,j) in pairs}
        pairs.update(additions)
    return pairs


def labels(seq,edges):
    vec={}
    scalar={}
    for v in seq:
        pred=[u for u,w in edges if w==v]
        own=(v[1],0) if v[0]=="A" else (0,v[1])
        vec[v]=tuple(max([own[j]]+[vec[u][j] for u in pred]) for j in range(2))
        scalar[v]=1+max([0]+[scalar[u] for u in pred])
    return vec,scalar


def coord_earlier(a,b):
    return a!=b and all(x<=y for x,y in zip(a,b))


def allowed_lists(nodes,edges):
    out=[]
    for seq in permutations(nodes):
        at={v:k for k,v in enumerate(seq)}
        if all(at[u]<at[v] for u,v in edges):
            out.append(seq)
    return out


def prefix_count(m,n,edges):
    table={(0,0):1}
    for i in range(m+1):
        for j in range(n+1):
            if i==j==0:
                continue
            frontier={"A":i,"B":j}
            closed=all(v[1]>frontier[v[0]] or u[1]<=frontier[u[0]] for u,v in edges)
            table[i,j]=(table.get((i-1,j),0)+table.get((i,j-1),0)) if closed else 0
    return table[m,n],table


def main():
    a1,a2,a3,b1,b2,b3=big=names(3,3)
    big_edges=chains(3,3)|{(a1,b2),(b2,a3)}
    seq=order(big,big_edges)
    vec,scalar=labels(seq,big_edges)
    check("fixed paper logical labels",vec,dict(zip(big,((1,0),(2,0),(3,2),(0,1),(1,2),(1,3)))))
    reach=transitive_reach(big,big_edges)
    check("scalar unequal does not imply relation",(scalar[a2]<scalar[b3],(a2,b3) in reach),(True,False))
    check("equal component supports real precedence",coord_earlier(vec[a1],vec[b2]),True)
    check("fixed incompatible pairs",(coord_earlier(vec[a2],vec[b2]),coord_earlier(vec[b2],vec[a2])),(False,False))
    check("main linear extensions",len(allowed_lists(big,big_edges)),12)
    count,tab=prefix_count(3,3,big_edges)
    check("main grid count",count,12)
    check("fixed closed prefix evidence",(tab[0,2],tab[1,2],tab[2,2]),(0,2,5))
    check("known cycle rejected",order(big,big_edges|{(a3,b1)}),None)
    bad=(a1,a2,b1)
    edges={(a2,b1)}
    v_bad,_=labels(order(bad,edges),edges)
    check("missing chain invalidates vector sufficiency",
          (coord_earlier(v_bad[a1],v_bad[b1]),(a1,b1) in transitive_reach(bad,edges)),(True,False))

    small=names(2,2)
    optional=tuple((a,b) for a,b in product(small,repeat=2) if a[0]!=b[0])
    good=cyclic=0
    for mask in product((False,True),repeat=len(optional)):
        edges=chains(2,2)|{e for flag,e in zip(mask,optional) if flag}
        lines=allowed_lists(small,edges)
        seq=order(small,edges)
        check("independent cycle decision",seq is not None,bool(lines))
        check("independent linear extension totals",prefix_count(2,2,edges)[0],len(lines))
        if seq is None:
            cyclic+=1
            continue
        v,_=labels(seq,edges)
        paths=transitive_reach(small,edges)
        check("all named pairs have exact reachable order",
              {(u,w) for u,w in product(small,repeat=2) if coord_earlier(v[u],v[w])},paths)
        good+=1
    check("entire finite subset grid",good+cyclic,256)
    print("HM056 offline paper partial-order labels PASS")
    print(f"fixed linear extensions=12; optional-edge graphs={good+cyclic}; acyclic={good}; cyclic={cyclic}")
    print("vector reachability, exact prefix count, fixed incomparable and missing-chain witnesses PASS")


if __name__=="__main__":
    main()
