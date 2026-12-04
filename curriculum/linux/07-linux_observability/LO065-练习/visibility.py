"""In-memory timeline only; no file or device testing."""
import argparse
from itertools import product

# Label, admission, visibility proof, writeback span, verified file and name boundaries.
CARDS = (
    ("A",1,2,(4,8),9,None),
    ("B",1,2,(7,8),12,None),
    ("C",1,2,(3,6),7,None),
    ("D",1,2,(3,6),7,10),
)
DUE = 8


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def verdict(edge, due):
    return "unknown" if edge is None else ("pass" if edge <= due else "late")


def release_verdict(file, name, due):
    if any(t is not None and t > due for t in (file,name)):
        return "late"
    if file is None or name is None:
        return "unknown"
    return "pass"


def summary(card):
    label, admitted, seen, (start,end), file, name = card
    require(admitted <= seen <= start <= end <= file)
    return (label,seen-admitted,start-admitted,end-start,file-end,
            verdict(seen,DUE),verdict(file,DUE),release_verdict(file,name,DUE))


def run():
    require(tuple(map(summary,CARDS))==(
       ("A",1,3,4,1,"pass","late","late"),
       ("B",1,6,1,4,"pass","late","late"),
       ("C",1,2,3,1,"pass","pass","unknown"),
       ("D",1,2,3,1,"pass","pass","late"),
    ))
    require([v[3][1] for v in CARDS[:2]]==[8,8])
    require((CARDS[0][4]-CARDS[0][1], CARDS[1][4]-CARDS[1][1])==(8,11))
    require(verdict(8,8)=="pass" and verdict(None,8)=="unknown")
    count=0
    for f,n,due in product((None,0,1,2,3,4), (None,0,1,2,3,4), range(5)):
        files = range(6) if f is None else (f,)
        names = range(6) if n is None else (n,)
        worlds = {max(ft,nt)<=due for ft,nt in product(files,names)}
        expected = "unknown" if len(worlds)>1 else ("pass" if True in worlds else "late")
        require(release_verdict(f,n,due)==expected)
        count+=1
    require(count==180)
    return "LO065 offline: same visibility=2/2/2/2; A/B writeback-end=8/8 file-confirm=9/12; deadline8 V=4pass F=2pass/2late release=3late/1unknown; grid=180"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
