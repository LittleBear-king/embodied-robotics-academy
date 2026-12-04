"""In-memory fictional I/O records only."""
import argparse
from itertools import product

# ID, queue acceptance, issue, final block completion, business receipt.
ROWS = (
    ("A",1,5,7,9),
    ("B",1,2,7,9),
    ("C",1,2,4,9),
    ("D",1,2,None,None),
)


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def split(row):
    name, admitted, issued, completed, heard = row
    require(admitted <= issued)
    if completed is None:
        return name, issued-admitted, None, None, None
    require(issued <= completed)
    if heard is None:
        return name, issued-admitted, completed-issued, None, None
    require(completed <= heard)
    return name, issued-admitted, completed-issued, heard-completed, heard-admitted


def area(intervals, window):
    l,h=window
    return sum(max(0,min(h,b)-max(l,a)) for a,b in intervals)


def run():
    require(tuple(map(split,ROWS))==(
        ("A",4,2,2,8),("B",1,5,2,8),("C",1,2,5,8),("D",1,None,None,None)))
    require(split(("late-capture",1,2,5,None))==("late-capture",1,3,None,None))
    q=((1,5),(1,2))
    s=((5,7),(2,7))
    require(area(q,(1,7))==5 and area(s,(1,7))==7)
    require(len(set(range(5,7))|set(range(2,7)))==5)
    require(len(set(range(5,7))&set(range(2,7)))==2)
    intervals=tuple((a,b) for a in range(6) for b in range(a,6))
    count=0
    for w,a,b in product(intervals,repeat=3):
        slow=sum((a[0]<=t<a[1])+(b[0]<=t<b[1]) for t in range(*w))
        require(area((a,b),w)==slow)
        count+=1
    require(count==9261)
    return "LO066 offline: A/B/C total=8/8/8; queue=4/1/1; in-flight=2/5/2; receipt-tail=2/2/5; D pending; AB queue-area=5 in-flight-area=7 busy-union=5; grid=9261"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
