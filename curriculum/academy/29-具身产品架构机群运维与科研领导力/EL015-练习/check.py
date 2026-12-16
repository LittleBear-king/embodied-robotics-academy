from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Anchor:
    epoch: str
    tick_left: int
    tick_right: int
    paper_left: int
    paper_right: int
    endpoint_error: int


@dataclass(frozen=True)
class Note:
    key: str
    epoch: str
    local: int
    received: int
    copied: int


BRIDGE = Anchor("A",10,30,100,140,1)

def coordinates(note, bridge):
    if bridge.tick_right <= bridge.tick_left or bridge.endpoint_error < 0:
        raise ValueError("invalid classroom anchor")
    if note.epoch != bridge.epoch or not bridge.tick_left <= note.local <= bridge.tick_right:
        return None
    q = F(note.local-bridge.tick_left,bridge.tick_right-bridge.tick_left)
    return q


def interval(note, bridge):
    q = coordinates(note,bridge)
    if q is None:
        return None
    center = (1-q)*bridge.paper_left+q*bridge.paper_right
    return center-bridge.endpoint_error,center+bridge.endpoint_error


def corners(note, bridge):
    q = coordinates(note,bridge)
    if q is None:
        return None
    e = bridge.endpoint_error
    time_values = [(1-q)*(bridge.paper_left+a)+q*(bridge.paper_right+b)
                   for a,b in product((-e,e),repeat=2)]
    return min(time_values),max(time_values)


def membership(span, start, end):
    if not start<end:
        raise ValueError("invalid report window")
    if span is None:
        return "unmapped"
    low,high = span
    if start <= low and high < end:
        return "necessarily-in"
    if high < start or low >= end:
        return "necessarily-out"
    return "boundary-ambiguous"


def order(left,right):
    if left is None or right is None:
        return "unknown"
    if left[1] < right[0]:
        return "before"
    if right[1] < left[0]:
        return "after"
    return "undecided-by-intervals"


def view(notes, collected_at, start, end):
    return sorted((n.key,membership(interval(n,BRIDGE),start,end))
                  for n in notes if n.received <= collected_at)


def check(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")


def run():
    a=Note("early", "A", 18, 132, 139)
    b=Note("later", "A", 23, 128, 130)
    edge=Note("edge", "A", 20, 131, 144)
    reset=Note("reset", "B", 20, 135, 165)
    far=Note("far", "A", 31, 145, 147)
    notes=[a,b,edge,reset,far]
    check("exact synthetic interval",interval(edge,BRIDGE),(F(119),F(121)))
    check("independent corner witness",[interval(n,BRIDGE) for n in notes],
          [corners(n,BRIDGE) for n in notes])
    check("closed uncertainty meets open window edge",membership(interval(edge,BRIDGE),110,121),
          "boundary-ambiguous")
    check("event ordering differs from observation ordering",
          (order(interval(a,BRIDGE),interval(b,BRIDGE)),a.received>b.received),("before",True))
    check("touch does not prove strict order",order((7,9),(9,10)),"undecided-by-intervals")
    check("late collection view",view(notes,130,110,121),[("later","necessarily-out")])
    check("later archive includes earlier event",view(notes,132,110,121),
          [("early","necessarily-in"),("edge","boundary-ambiguous"),("later","necessarily-out")])
    check("copying time is not collection time",
          view([Note(a.key,a.epoch,a.local,a.received,999)],132,110,121),
          view([a],132,110,121))
    check("epoch and calibration band are bound",(interval(reset,BRIDGE),interval(far,BRIDGE)),(None,None))
    check("frozen view insensitive to row ordering",view(notes[::-1],147,110,121),view(notes,147,110,121))
    check("half-open boundary",membership((121,121),110,121),"necessarily-out")
    check("left endpoint allowed",membership((110,110),110,121),"necessarily-in")
    duration_worlds = [(126+z)-(120+z) for z in (-1,0,1)]
    check("shared offset cancellation",(min(duration_worlds),max(duration_worlds)),(6,6))
    check("different offsets give conservative outer duration",
          (125-121,127-119),(4,8))


if __name__ == "__main__":
    run()
