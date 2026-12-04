"""Exact finite-population estimands and their least-squares minimizers."""
from fractions import Fraction as F
import json

def estimand(samples, mode):
    live = [list(map(F,s)) for s in samples if s]
    if not live: return None
    if mode == "sample": return sum(sum(s)/len(s) for s in live)/len(live)
    if mode == "token": return sum(map(sum,live))/sum(map(len,live))
    raise ValueError(mode)

def gradient(samples, mode, w):
    y=estimand(samples,mode)
    return None if y is None else F(w)-y

def finite_ratio(groups):
    """Expected self-normalized estimator over equiprobable nonempty batches."""
    z=[estimand(batch,"token") for batch in groups]
    live=[x for x in z if x is not None]
    return sum(live)/len(live) if live else None

if __name__=="__main__":
    s=[[0],[2,2,2]]
    out={k:str(v) for k,v in dict(
        token_min=estimand(s,"token"), sample_min=estimand(s,"sample"),
        token_gradient=gradient(s,"token",F(5,4)),
        sample_gradient=gradient(s,"sample",F(5,4)),
        singleton_ratio_expectation=finite_ratio([[u] for u in s])).items()}
    print(json.dumps(out,indent=2))
