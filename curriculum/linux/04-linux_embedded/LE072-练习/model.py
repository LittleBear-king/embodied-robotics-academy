from fractions import Fraction
import json
import math
from pathlib import Path

def quantile(xs,p):
    if not xs or not 0<p<=1:
        raise ValueError("unsupported percentile")
    return sorted(xs)[math.ceil(len(xs)*p)-1]

def metrics(samples,threshold):
    if type(threshold) is not int or threshold<0 or not samples or any(
            v is not None and (type(v) is not int or v<0) for v in samples):
        raise ValueError("observation contract")
    xs=[v for v in samples if v is not None]
    m=Fraction(sum(xs),len(xs)) if xs else None
    run=upper=longest=possible=0
    for v in samples:
        high=v is not None and v>threshold
        run=run+1 if high else 0
        upper=upper+1 if high or v is None else 0
        longest=max(run,longest)
        possible=max(upper,possible)
    high=sum(v>threshold for v in xs)
    missing=len(samples)-len(xs)
    return {"mean":str(m) if m is not None else None,
            "variance":str(sum((v-m)**2 for v in xs)/len(xs)) if xs else None,
            "p95":quantile(xs,Fraction(95,100)) if xs else None,
            "p99":quantile(xs,Fraction(99,100)) if xs else None,
            "max":max(xs) if xs else None,"n":len(samples),"observed":len(xs),
            "exceed":[high,high+missing],"longest":[longest,possible],
            "observed_pairs":sum(a is not None and b is not None for a,b in zip(samples,samples[1:])),
            "variation":sum(abs(a-b) for a,b in zip(samples,samples[1:]) if a is not None and b is not None)}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({k:metrics(v,f["threshold"]) for k,v in f.items() if k!="threshold"},sort_keys=True))
