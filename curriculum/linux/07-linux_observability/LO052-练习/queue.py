"""Fictional labelled wait intervals, no real task or system inputs."""
import argparse
import json
from collections import Counter
from fractions import Fraction
from itertools import product

WIDTH = 6
QUEUES = ("Q0", "Q1", "unlocated")
CARDS = (
    ("a", "completed", ((0,3,"Q0"),)),
    ("b", "completed", ((1,2,"Q0"),(2,5,"Q1"))),
    ("c", "completed", ((0,2,"Q1"),)),
    ("d", "right-censored", ((4,6,"Q0"),)),
    ("e", "left-censored", ((0,1,"Q1"),)),
    ("f", "unpaired", ((3,4,"unlocated"),)),
)


def account(width, cards):
    if width < 1 or len({card[0] for card in cards}) != len(cards):
        raise ValueError("invalid window or duplicate ticket")
    depths = {q: [0]*width for q in QUEUES}
    completed, clipped = {}, {}
    by_location = Counter()
    for ticket, label, segments in cards:
        if not segments or label not in {"completed","right-censored","left-censored","unpaired"}:
            raise ValueError("invalid episode")
        prior = None
        duration = 0
        for begin, end, queue in segments:
            if (not 0 <= begin < end <= width or queue not in QUEUES
                    or (prior is not None and begin != prior)):
                raise ValueError("overlap, gap, or invalid position")
            for slot in range(begin,end):
                depths[queue][slot] += 1
            duration += end-begin
            by_location[queue] += end-begin
            prior = end
        (completed if label == "completed" else clipped)[ticket] = duration
    total = [sum(depths[q][s] for q in QUEUES) for s in range(width)]
    areas = {q: sum(v) for q, v in depths.items()}
    if areas != {q: by_location[q] for q in QUEUES}:
        raise ValueError("unbalanced synthetic accounting")
    return {"depths":depths,"total_depth":total,"areas":areas,
            "total_area":sum(total),"completed":completed,"clipped":clipped,
            "mean_depth":str(Fraction(sum(total),width))}


def require(test,label):
    if not test:
        raise SystemExit(label)


def report():
    r=account(WIDTH,CARDS)
    require(r["depths"]=={"Q0":[1,2,1,0,1,1],"Q1":[2,1,1,1,1,0],
                          "unlocated":[0,0,0,1,0,0]}, "depth positions")
    require(r["total_depth"]==[3,3,2,2,2,1] and r["mean_depth"]=="13/6", "total depth")
    require(r["completed"]=={"a":3,"b":4,"c":2} and r["clipped"]=={"d":2,"e":1,"f":1},
            "complete and clipped")
    require(r["areas"]=={"Q0":6,"Q1":6,"unlocated":1} and r["total_area"]==13,
            "area decomposition")
    require(account(WIDTH,tuple(reversed(CARDS)))==r,"ticket order")
    for broken in (CARDS+(CARDS[0],), (("x","completed",((0,3,"Q0"),(2,4,"Q1"))),),
                   (("x","completed",((0,2,"Q0"),(3,4,"Q1"))),)):
        try:
            account(WIDTH,broken)
        except ValueError:
            pass
        else:
            raise SystemExit("bad episode accepted")
    segments = tuple((s,e) for s in range(WIDTH) for e in range(s+1,WIDTH+1))
    grid = 0
    for (a,b),(c,d) in product(segments,repeat=2):
        test = account(WIDTH,(("a","completed",((a,b,"Q0"),)),
                              ("b","completed",((c,d,"Q1"),))))
        oracle = [int(a<=i<b)+int(c<=i<d) for i in range(WIDTH)]
        require(test["total_depth"]==oracle and test["total_area"]==(b-a)+(d-c),
                "rectangle oracle")
        grid += 1
    require(grid==441,"grid size")
    return {**r,"grid":grid,"groups":7}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
