from argparse import ArgumentParser
import csv
from fractions import Fraction as Q
from itertools import product
from math import sin, pi, exp, isfinite
from pathlib import Path
import sys

NS = (8,16)
DS = (Q(1,320), Q(1,1280))
XS = (Q(1,4),Q(1,2),Q(3,4))
TS = (Q(1,40),Q(1,20),Q(1,10))


def idx(value, spacing, limit):
    k = value/spacing
    if k.denominator != 1 or not 0 <= k <= limit:
        raise ValueError("not an exact in-range sample")
    return k.numerator


def run(n, dt):
    r = float(dt*n*n)
    u = [sin(pi*j/n) if 0 < j < n else 0.0 for j in range(n+1)]
    # Highest resolved sine mode, spatially resolution-specific: diagnostic only.
    w = [0.001*sin((n-1)*pi*j/n) if 0 < j < n else 0.0 for j in range(n+1)]
    end = idx(TS[-1],dt,128)
    points = [idx(x,Q(1,n),n) for x in XS]
    stops = {idx(t,dt,end):t for t in TS}
    rows = []
    initial = max(map(abs,w))
    for step in range(1,end+1):
        u = update(u,r)
        w = update(w,r)
        if step in stops:
            for x,j in zip(XS,points):
                t = stops[step]
                ref = sin(pi*float(x))*exp(-pi*pi*float(t))
                rows.append((n,dt,dt*n*n,x,t,u[j],ref,u[j]-ref))
    g = 1-4*r*sin((n-1)*pi/(2*n))**2
    growth = max(map(abs,w))/initial
    if not all(isfinite(v) for v in u+w) or abs(growth-abs(g)**end)>max(1e-12,1e-9*abs(g)**end):
        raise RuntimeError("high mode check")
    return rows,(r,g,growth)


def update(u,r):
    return [0.0]+[b+r*(a-2*b+c) for a,b,c in zip(u,u[1:],u[2:])]+[0.0]


def main():
    p = ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    args = p.parse_args()
    rows, summaries, center, errors, stable = [], [], {}, {}, {}
    for n,d in product(NS,DS):
        results,(r,g,growth) = run(n,d)
        rows.extend((*result[:5],*(f"{v:.12g}" for v in result[5:])) for result in results)
        errors[n,d]=err=max(abs(row[-1]) for row in results)
        center[n,d]=next(row[5] for row in results if row[3:5]==(Q(1,2),Q(1,10)))
        stable[n,d]=abs(g)<=1
        summaries.append((n,d,f"{r:.4g}",f"{g:.9g}",f"{growth:.9g}",
                          f"{err:.9g}","no-growth" if stable[n,d] else "growth",
                          "above" if center[n,d]>0.373 else "not-above"))
    a,b,c,d = ((n,s) for n,s in product(NS,DS))
    if [stable[k] for k in (a,b,c,d)]!=[True,True,False,True]:
        raise RuntimeError("unexpected stability pattern")
    if not center[a]<0.373<center[b] or not center[d]<0.373<center[b]:
        raise RuntimeError("expected threshold flips")
    if not errors[d]<errors[b] or not errors[a]<errors[b]:
        raise RuntimeError("unexpected change of error")
    for bad in ((Q(1,3),Q(1,8),8),(Q(1,1000),DS[0],128),
                (Q(2),Q(1,8),8),(Q(-1,8),Q(1,8),8)):
        try:
            idx(*bad)
        except ValueError:
            pass
        else:
            raise RuntimeError("invalid pairing not rejected")
    header = ("cells","dt","r","highest_mode_multiplier","highest_mode_growth",
              "max_observed_abs_error","mode_status","center_vs_0.373")
    if args.new_dir is not None:
        args.new_dir.mkdir()
        for name,h,data in (("sweep.csv",header,summaries),
                ("observations.csv",("cells","dt","r","x","t","estimate","exact","signed_error"),rows)):
            with (args.new_dir/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*data])
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*summaries])


if __name__=="__main__":
    main()
