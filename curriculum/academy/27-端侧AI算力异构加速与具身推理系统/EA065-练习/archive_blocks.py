from collections import defaultdict
from itertools import product
from typing import NamedTuple


class Slip(NamedTuple):
    batch: str
    page: int
    made: int
    until: int
    mark: str


S = (
    Slip("II",1,4,11,"leaf"), Slip("I",1,3,12,"leaf"),
    Slip("II",1,2,9,"leaf"), Slip("I",2,2,9,"ring"),
    Slip("II",2,3,10,"ring"), Slip("II",2,3,10,"ring"),
    Slip("II",2,3,10,"star"), Slip("II",2,10,12,"ring"),
    Slip("III",1,3,12,"leaf"), Slip("II",2,9,9,"ring"),
)


def need(test,label):
    if not test:
        raise ValueError(label)


def screen(s,point):
    if s.page not in (1,2) or not 0<=s.made<s.until:
        return "bad metadata"
    if s.batch not in ("I","II"):
        return "unknown issue"
    if s.made>point:
        return "not yet"
    old=s.batch=="I"
    expired=s.until<=point
    return {(False,False):"candidate",(True,False):"old",
            (False,True):"expired",(True,True):"old and expired"}[old,expired]


def combine(rows,point):
    by_page=defaultdict(set)
    for s in rows:
        if screen(s,point)=="candidate":
            by_page[s.page].add(s.mark)
    return tuple((n,tuple(sorted(by_page[n]))) for n in (1,2))


def independent(s,point):
    if s.page<1 or s.page>2 or s.made<0 or s.made>=s.until:
        return "bad metadata"
    if s.batch not in ("I","II"):
        return "unknown issue"
    if point<s.made:
        return "not yet"
    tags=[tag for hit,tag in ((s.batch!="II","old"),(point not in range(s.made,s.until),"expired")) if hit]
    return " and ".join(tags) if tags else "candidate"


def main():
    expected=("candidate","old","expired","old and expired","candidate",
              "candidate","candidate","not yet","unknown issue","bad metadata")
    for i,(s,label) in enumerate(zip(S,expected),1):
        got=screen(s,9)
        need(got==label==independent(s,9),"hand row")
        print(i,got)
    count=0
    for e,p,a,b,point in product(("I","II","III"),(1,2,3),range(5),range(5),range(5)):
        s=Slip(e,p,a,b,"leaf")
        need(screen(s,point)==independent(s,point),"independent ranges")
        count+=1
    actual=combine(S,9)
    need(actual==((1,("leaf",)),(2,("ring","star"))),"conflict")
    need(combine(tuple(reversed(S)),9)==actual,"order")
    need(combine(S[:6],9)==((1,("leaf",)),(2,("ring",))),"duplicate")
    need(combine((S[0],S[3]),9)==((1,("leaf",)),(2,())),"empty after filter")
    print(actual)
    print(f"{count} range checks; 10 hand rows; 4 reconciliation controls")


if __name__=="__main__":
    main()
