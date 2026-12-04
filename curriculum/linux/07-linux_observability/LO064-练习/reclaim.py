"""Synthetic accounting only: no actual memory actions or external inputs."""
import argparse
from itertools import product

WINDOW = (1,7)
A = (("direct",2,6),("direct",3,5),("background",5,8))
B = (("direct",8,10),("direct",9,11),("background",2,6))
# Independent paper counters: scanned, reclaimed, allocated in scope.
PAGES = ((12,5,3),(12,5,7))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def span(w, segments):
    clipped = sorted((max(w[0],a),min(w[1],b)) for a,b in segments)
    finish = w[0]
    total = 0
    for lo,hi in clipped:
        if hi>lo:
            total += max(0,hi-max(finish,lo))
            finish=max(finish,hi)
    return total


def report_segments(rows):
    direct=[(a,b) for t,a,b in rows if t=="direct"]
    bg=[(a,b) for t,a,b in rows if t=="background"]
    d,g,u=(span(WINDOW,s) for s in (direct,bg,direct+bg))
    return d,g,u,d+g-u


def run():
    require(report_segments(A)==(4,2,5,1))
    require(report_segments(B)==(0,4,4,0))
    require([r-a for _,r,a in PAGES]==[2,-2])
    require(len({(s,r) for s,r,_ in PAGES})==1)
    count=0
    intervals=tuple((a,b) for a in range(6) for b in range(a,6))
    for w,a,b in product(intervals, repeat=3):
        expected=len(set(range(*w)) & (set(range(*a))|set(range(*b))))
        require(span(w,(a,b))==expected)
        count+=1
    require(count==9261)
    return "LO064 offline: A/B scans=12/12 reclaimed=5/5; request direct=4/0 background=2/4 union=5/4 overlap=1/0; pool net=+2/-2; grid=9261"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
