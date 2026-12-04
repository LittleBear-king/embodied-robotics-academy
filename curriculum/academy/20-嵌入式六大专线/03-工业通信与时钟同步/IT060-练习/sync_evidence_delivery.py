from dataclasses import dataclass, replace
from itertools import product


@dataclass(frozen=True)
class Node:
    name: str
    era: int
    plane: str


@dataclass(frozen=True)
class Link:
    child: Node
    parent: Node
    window: tuple[int, int]
    error: tuple[int, int]
    provenance: str
    grade: str = "HARD"


@dataclass(frozen=True)
class Root:
    at: Node
    scale: str
    window: tuple[int, int]
    error: tuple[int, int]
    provenance: str
    grade: str = "HARD"


def added(a,b):
    return a[0]+b[0],a[1]+b[1]


def validate(pair):
    if pair[0] > pair[1]:
        raise ValueError("reversed interval")


def covers(window,query):
    validate(window)
    validate(query)
    return window[0] <= query[0] <= query[1] <= window[1]


def walk(node, links, query, stop=None):
    validate(query)
    chain = {node:(0,0)}
    while node != stop:
        choices = {l for l in links if l.child == node}
        if len(choices) != 1:
            return chain,"MISSING_LINK" if not choices else "AMBIGUOUS_LINK"
        link = next(iter(choices))
        validate(link.error)
        if not covers(link.window,query):
            return chain,"WINDOW_GAP"
        if link.grade != "HARD" or not link.provenance:
            return chain,"UNQUALIFIED_LINK"
        if link.parent in chain:
            return chain,"CYCLE"
        chain[link.parent] = added(chain[node],link.error)
        node = link.parent
    return chain,"REACHED"


def evaluate(interval,budget):
    if budget < 0:
        raise ValueError("negative threshold")
    low,high = interval
    return ("PROVED" if -budget <= low <= high <= budget else
            "VIOLATED" if high < -budget or low > budget else "STRADDLES")


def relative(a,b,links,query,budget):
    left, ls = walk(a,links,query)
    right,rs = walk(b,links,query)
    if "CYCLE" in (ls,rs):
        return "UNKNOWN_CYCLE",None
    common = next((n for n in left if n in right),None)
    if common is None:
        return f"UNKNOWN_NO_COMMON_ANCHOR({ls},{rs})",None
    x,y = left[common],right[common]
    interval = (x[0]-y[1],x[1]-y[0])
    return evaluate(interval,budget),interval


def absolute(node,links,root,query,scale,budget):
    if root is None:
        return "UNKNOWN_NO_EXTERNAL_ANCHOR",None
    if root.scale != scale:
        return "UNKNOWN_SCALE",None
    validate(root.error)
    if not covers(root.window,query):
        return "UNKNOWN_ROOT_WINDOW",None
    if root.grade != "HARD" or not root.provenance:
        return "UNKNOWN_UNQUALIFIED_ROOT",None
    chain,status = walk(node,links,query,root.at)
    if status != "REACHED":
        return "UNKNOWN_"+status,None
    interval = added(chain[root.at],root.error)
    return evaluate(interval,budget),interval


def main():
    fixed = 0
    def eq(got,want):
        nonlocal fixed
        assert got == want,(got,want)
        fixed += 1

    def invalid(fn,message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message,str(err)
            fixed += 1
        else:
            raise AssertionError("expected rejection")

    a,b = Node("A",1,"sample"), Node("B",1,"sample")
    m = Node("local reference",4,"pulse")
    links = [Link(a,m,(0,80),(1,3),"paper-A"),
             Link(b,m,(0,80),(-2,0),"paper-B")]
    root = Root(m,"paper-external",(0,60),(-4,4),"paper-calibration")
    query = (20,40)
    eq(relative(a,b,links,query,5),("PROVED",(1,5)))
    eq(relative(a,b,links,query,4),("STRADDLES",(1,5)))
    eq(relative(a,b,links,query,0),("VIOLATED",(1,5)))
    eq(absolute(a,links,None,query,"paper-external",8),("UNKNOWN_NO_EXTERNAL_ANCHOR",None))
    eq(absolute(a,links,root,query,"paper-external",8),("PROVED",(-3,7)))
    eq(absolute(a,links,replace(root,error=(-8,8)),query,"paper-external",8),
       ("STRADDLES",(-7,11)))
    eq(absolute(a,links,replace(root,error=(9,11)),query,"paper-external",8),
       ("VIOLATED",(10,14)))
    eq(absolute(a,links,root,(20,60),"paper-external",8),("PROVED",(-3,7)))
    eq(absolute(a,links,root,(20,61),"paper-external",8),("UNKNOWN_ROOT_WINDOW",None))
    eq(relative(a,b,links,(20,61),5),("PROVED",(1,5)))
    eq(absolute(a,links,root,query,"different-external",8),("UNKNOWN_SCALE",None))
    eq(absolute(a,links,replace(root,grade="AVERAGE"),query,"paper-external",8),
       ("UNKNOWN_UNQUALIFIED_ROOT",None))
    eq(absolute(a,links,replace(root,provenance=""),query,"paper-external",8),
       ("UNKNOWN_UNQUALIFIED_ROOT",None))
    eq(absolute(replace(a,plane="software callback"),links,root,query,"paper-external",8),
       ("UNKNOWN_MISSING_LINK",None))
    eq(absolute(replace(a,era=2),links,root,query,"paper-external",8),
       ("UNKNOWN_MISSING_LINK",None))
    eq(absolute(a,[replace(links[0],window=(0,39)),links[1]],root,query,"paper-external",8),
       ("UNKNOWN_WINDOW_GAP",None))
    eq(absolute(a,[replace(links[0],grade="SUMMARY"),links[1]],root,query,"paper-external",8),
       ("UNKNOWN_UNQUALIFIED_LINK",None))
    eq(absolute(a,[*links,replace(links[0],error=(0,0))],root,query,"paper-external",8),
       ("UNKNOWN_AMBIGUOUS_LINK",None))
    eq(relative(a,b,[*links,Link(m,a,(0,80),(0,0),"cycle")],query,5),("UNKNOWN_CYCLE",None))
    h = Node("hardware",1,"latch")
    path = [replace(links[0],parent=h),Link(h,m,(10,50),(-1,2),"paper-H"),links[1]]
    eq(absolute(a,path,root,query,"paper-external",8),("STRADDLES",(-4,9)))
    eq(relative(a,b,path,query,7),("PROVED",(0,7)))
    eq(relative(a,b,path,(20,51),7)[1],None)
    eq(relative(a,b,links[::-1]+[links[0]],query,5),("PROVED",(1,5)))
    invalid(lambda: relative(a,b,links,(40,20),5),"reversed interval")

    grid = 0
    for alo,aw,blo,bw,rlo,rw in product(range(-2,3),range(3),range(-2,3),range(3),range(-2,3),range(3)):
        pa = alo,alo+aw
        pb = blo,blo+bw
        rr = rlo,rlo+rw
        relations = [replace(links[0],error=pa),replace(links[1],error=pb)]
        xs = range(pa[0],pa[1]+1)
        ys = range(pb[0],pb[1]+1)
        common = range(rr[0],rr[1]+1)
        comparisons = {(shared+x)-(shared+y) for shared,x,y in product(common,xs,ys)}
        abs_values = {shared+x for shared,x in product(common,xs)}
        assert relative(a,b,relations,query,5)[1] == (min(comparisons),max(comparisons))
        assert absolute(a,relations,replace(root,error=rr),query,"paper-external",8)[1] == (
            min(abs_values),max(abs_values))
        grid += 1
    print("SYNTHETIC ONLY; no real clock, network, or device access")
    print("internal relative:",relative(a,b,links,query,5),
          "external absolute:",absolute(a,links,None,query,"paper-external",8))
    print(f"PASS: {fixed} fixed checks and {grid} relative/absolute evidence contrasts")


if __name__ == "__main__":
    main()
