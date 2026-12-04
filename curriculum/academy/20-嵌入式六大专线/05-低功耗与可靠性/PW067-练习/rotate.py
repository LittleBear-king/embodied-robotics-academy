"""Memory-only shelf accounting. No flash access, detection or recovery."""
from itertools import product

def scan(blocks,start,need,reserve):
    n=len(blocks)
    possible=False
    for step in range(n):
        j=(start+step)%n
        status,space=blocks[j]
        if space < need+reserve:
            continue
        if status=="unknown":
            possible=True
        if status=="usable":
            updated=blocks[:j]+(("usable",space-need),)+blocks[j+1:]
            return "placed",j,updated,(j+1)%n
    return ("unresolved" if possible else "insufficient"),None,blocks,start

def independent(blocks,start,need,reserve):
    available={i for i,(state,space) in enumerate(blocks)
               if state=="usable" and max(space-reserve,0)>=need}
    upper=available|{i for i,(state,space) in enumerate(blocks)
                    if state=="unknown" and max(space-reserve,0)>=need}
    if not available:
        return ("unresolved" if upper else "insufficient"),None,blocks,start
    indexed=tuple(range(len(blocks)))
    order=indexed[start:]+indexed[:start]
    j=next(i for i in order if i in available)
    after=tuple((st,s-need if i==j else s) for i,(st,s) in enumerate(blocks))
    return "placed",j,after,order[(order.index(j)+1)%len(order)]

def need(ok,item):
    if not ok:
        raise ValueError(item)

def main():
    u,b,x="usable","bad","unknown"
    anchors=(
        (((u,2),(u,2)),0,3,0,"insufficient",None),
        (((b,3),(u,2),(u,1)),0,2,0,"placed",1),
        (((x,3),(u,1)),0,2,0,"unresolved",None),
        (((x,1),(u,1)),0,2,0,"insufficient",None),
        (((u,3),(u,3),(b,3)),2,2,0,"placed",0),
        (((u,2),(u,3)),0,2,1,"placed",1),
        (((x,3),(u,3)),0,2,0,"placed",1),
        (((b,3),(b,3)),1,1,0,"insufficient",None),
    )
    for blocks,start,size,reserve,state,index in anchors:
        a=scan(blocks,start,size,reserve)
        need(a==independent(blocks,start,size,reserve) and a[:2]==(state,index),("anchor",a))
    count=0
    menu=tuple(product((u,b,x),range(4)))
    for n in (1,2,3):
        for blocks in product(menu,repeat=n):
            for start,size,reserve in product(range(n),range(1,5),range(2)):
                a=scan(blocks,start,size,reserve)
                need(a==independent(blocks,start,size,reserve),("grid",blocks,start,size,reserve))
                if a[0]!="placed":
                    need(a[2] is blocks and a[3]==start,("mutation",a))
                else:
                    need(sum(s for _,s in blocks)-sum(s for _,s in a[2])==size,
                         ("charge",a))
                b1=scan(a[2],a[3],size,reserve)
                need(b1==independent(a[2],a[3],size,reserve),("continued",b1))
                count+=1
    print(f"anchors={len(anchors)} first_steps={count} second_steps={count} media=not-run")
    print("fragmented",scan(((u,2),(u,2)),0,3,0)[:2],
          "unknown",scan(((x,3),(u,1)),0,2,0)[:2])
if __name__ == "__main__":
    main()
