"""LR021: exact synthetic encoder intervals and independent integer witness enumeration."""
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction as F
from math import ceil, floor
import json

N = 16


def require(check, why):
    if not check:
        raise ValueError(why)


def infer(q0, q1, bound):
    if not (0 <= q0 < N and 0 <= q1 < N):
        return "bad_code", []
    if bound is None:
        return "unknown_bound", []
    require(bound >= 0, "negative bound")
    raw = q1-q0
    out = []
    for j in range(floor((-bound-1-raw)/N), ceil((bound+1-raw)/N)+1):
        d = raw+j*N
        lo, hi = max(F(-bound), F(d-1)), min(F(bound), F(d+1))
        lc, hc = lo > d-1, hi < d+1
        if lo < hi or (lo == hi and lc and hc):
            out.append((d, lo, hi, lc, hc))
    return ("contradiction", "unique", "ambiguous")[min(2,len(out))], out


def paper_witnesses():
    witness = defaultdict(dict)
    for t0 in range(16*8):
        n0 = t0//8
        for t1 in range(-21*8,37*8):
            n1 = t1//8
            q1 = n1 % N
            distance = abs(t1-t0)
            d = n1-n0
            group = witness[n0,q1]
            if d not in group or distance < group[d]:
                group[d] = distance
    cases = 0
    for i in range(N):
        for j in range(N):
            for b in range(21):
                reference = sorted(d for d, dist in witness[i,j].items() if dist <= b*8)
                calc = [row[0] for row in infer(i,j,F(b))[1]]
                require(reference == calc, ("different witness set",i,j,b))
                cases += 1
    return cases


def event_difference(start, end):
    era0, seq0, l0, h0 = start
    era1, seq1, l1, h1 = end
    if era0 != era1:
        return "unrelated_epoch", None
    if seq0 >= seq1:
        return "not_new_event", None
    if l0 > h0 or l1 > h1 or l1 <= h0:
        return "order_unknown", None
    return "valid", (l1-h0,h1-l0)


def report():
    states = {name:infer(q0,q1,lim) for name,q0,q1,lim in (
        ("forward",15,1,F(3)), ("half_circle",0,8,F(8)), ("touch_only",0,8,F(7)),
        ("repeated",7,7,F(2)), ("repeated_full",7,7,F(16)), ("limit_clips",15,1,F(2)),
        ("fractional",15,1,F(3,2)), ("zero_fixed",7,7,F(0)),
        ("absent_bound",15,1,None), ("malformed",16,1,F(3)))}
    require(states["forward"] == ("unique", [(2,1,3,False,False)]), "crossing")
    require(states["limit_clips"] == ("unique", [(2,1,2,False,True)]), "clipped ends")
    require(states["fractional"] == ("unique", [(2,1,F(3,2),False,True)]), "fractional")
    require(states["touch_only"] == ("contradiction",[]), "open touch")
    require(states["half_circle"] == ("ambiguous", [(-8,-8,-7,True,False),
                                                      (8,7,8,False,True)]), "half-turn")
    require(states["repeated"] == ("unique",[(0,-1,1,False,False)]), "same code")
    require(states["zero_fixed"] == ("unique",[(0,0,0,True,True)]), "singleton")
    require([r[0] for r in states["repeated_full"][1]] == [-16,0,16], "full turn")
    require(states["malformed"][0] == "bad_code" and
            states["absent_bound"][0] == "unknown_bound", "explicit unknown")
    early = ("era-A",1,99,101)
    late = ("era-A",2,118,122)
    clocks = {"valid":event_difference(early,late),
              "reset":event_difference(early,("era-B",2,118,122)),
              "overlap":event_difference(early,("era-A",2,101,104)),
              "republication":event_difference(early,early)}
    require(clocks == {"valid":("valid",(17,23)), "reset":("unrelated_epoch",None),
                       "overlap":("order_unknown",None), "republication":("not_new_event",None)},
            "clock evidence")
    lo,hi = clocks["valid"][1]
    cap = F(1,10)
    joint_pos = infer(15,1,cap*hi)
    require(joint_pos == ("unique", [(2,1,F(23,10),False,True)]), "coupled displacement")
    average = [F(1,hi), F(3,lo)]
    loose = (cap*hi)/lo
    require(loose == F(23,170) > cap, "dependency")
    require(floor(F(-1,4)) % N == 15, "signed floor")
    require((floor(F(63,4)) % N, floor(F(69,4)) % N) == (15,1), "known witness")
    cases = paper_witnesses()
    require(cases == 5376, "grid size")
    return {"states":states, "clocks":clocks, "independent_cases":cases,
            "unlinked_rate_bounds":average, "unlinked_rate_endpoints":"open",
            "joint_rate_upper":cap, "naive_rate_upper":loose}


def main():
    parser = ArgumentParser()
    parser.add_argument("--report",action="store_true",required=True)
    parser.parse_args()
    print(json.dumps(report(),sort_keys=True,default=str,separators=(",",":")))


if __name__ == "__main__":
    main()
