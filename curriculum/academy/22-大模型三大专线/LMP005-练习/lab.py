"""Two distinct finite-population quantiles, based on synthetic inter-token gaps."""
from fractions import Fraction as F
from math import ceil
import json

def q_nearest(values,p):
    p=F(p)
    if not 0<p<=1: raise ValueError("0 < p <= 1")
    return sorted(values)[ceil(p*len(values))-1] if values else None

def measure(gaps,p=F(9,10)):
    if any(x<0 for seq in gaps for x in seq):raise ValueError("negative gap")
    live=[s for s in gaps if s]
    means=[F(sum(s),len(s)) for s in live]
    tokens=[x for s in live for x in s]
    return dict(total_requests=len(gaps),measurable_requests=len(live),
                gap_count=len(tokens),q_request_mean=q_nearest(means,p),q_gap=q_nearest(tokens,p))

A=[[80,80] for _ in range(9)]+[[10]*300,[]]
B=[[40,40] for _ in range(9)]+[[40]*300,[]]
if __name__=="__main__":
    print(json.dumps({k:{p:measure(v,p) for p in ("9/10","19/20","99/100")}
                      for k,v in (("A",A),("B",B))},default=str,indent=2))
