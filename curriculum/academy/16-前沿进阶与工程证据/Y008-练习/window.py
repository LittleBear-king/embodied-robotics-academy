from itertools import product, combinations

def candidates(left,right,offset,width):
    return frozenset((i,j) for i,t in enumerate(left) for j,s in enumerate(right)
                     if abs(t+offset-s)<=width)

def allocation(edges,n):
    # 逐行递归分配或弃权。返回全部最大基数方案，而不只返回一个。
    def walk(i,used):
        if i==n:
            return (frozenset(),)
        results=list(walk(i+1,used))
        for a,b in sorted(edges):
            if a==i and b not in used:
                for tail in walk(i+1,used|{b}):
                    results.append(tail|{(a,b)})
        limit=max(map(len,results))
        return tuple(r for r in results if len(r)==limit)
    return frozenset(walk(0,set()))

def independent(edges):
    # 独立判据：按大小枚举边子集，检验两边顶点投影各自无重复。
    listing=tuple(sorted(edges))
    for n in range(len(listing),-1,-1):
        valid=frozenset(frozenset(s) for s in combinations(listing,n)
              if len({a for a,_ in s})==n and len({b for _,b in s})==n)
        if valid:
            return valid
    raise RuntimeError("空匹配应可行")

def summary(left,right,offsets,width):
    if not offsets:
        return "缺桥",None
    world_methods=[allocation(candidates(left,right,o,width),len(left)) for o in offsets]
    all_choices=frozenset.union(*world_methods)
    counts={len(s) for s in all_choices}
    return "条件分配", (min(counts),max(counts),frozenset.intersection(*all_choices))

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    fixed={ (0,0),(1,1) }
    anchors=[
      ((0,2),(1,3),(0,),1,("条件分配",(2,2,fixed))),
      ((0,2),(1,),(0,),1,("条件分配",(1,1,set()))),
      ((0,6),(2,4),(-2,2),0,("条件分配",(1,1,set()))),
      ((0,),(1,),(),1,("缺桥",None)),
      ((0,),(4,),(0,),1,("条件分配",(0,0,set()))),
      ((0,),(0,),(0,1),0,("条件分配",(0,1,set()))),
      ((0,3),(0,3),(0,),0,("条件分配",(2,2,fixed))),
    ]
    for left,right,offsets,width,expect in anchors:
        check(summary(left,right,offsets,width)==expect,(left,right))
    a,b=(0,6),(2,4)
    pooled=candidates(a,b,-2,0)|candidates(a,b,2,0)
    check(allocation(pooled,2)=={frozenset(fixed)},"跨世界假二对")
    universe=tuple(product(range(3),repeat=2))
    count=0
    for mask in range(1<<len(universe)):
        edges=frozenset(e for i,e in enumerate(universe) if mask&(1<<i))
        check(allocation(edges,3)==independent(edges),mask)
        count+=1
    looks=0
    for left,right,offset in product(combinations(range(5),2),combinations(range(5),2),range(-1,2)):
        for width in range(3):
            actual=candidates(left,right,offset,width)
            ref=frozenset((i,j) for i,t in enumerate(left) for j,s in enumerate(right)
                          if t in range(s-offset-width,s-offset+width+1))
            check(actual==ref,(left,right,offset,width))
            looks+=1
    check((count,looks)==(512,900),(count,looks))
    print(f"8 手算锚点、{count} 图递归/边子集独立一致、{looks} 合成窗对比一致。")
    print("共享桥世界各最多一对，边并集会造假二对；候选或条件必选≠真实身份。")

if __name__ == "__main__":
    main()
