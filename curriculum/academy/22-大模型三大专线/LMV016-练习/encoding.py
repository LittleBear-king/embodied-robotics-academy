"""Offline mapping of invented archived readings; no devices or motion."""
from fractions import Fraction as F
from pathlib import Path
import json
P=Path(__file__).resolve().parent
def decode(reading, c):
    if type(reading) is not int or not 0<=reading<c["cycle"]: raise ValueError("reading outside cycle")
    z,n,s,g=(c[k] for k in ("zero","cycle","sign","gear"))
    if any(type(x) is not int for x in (z,n,s,g)) or not 0<=z<n or s not in (-1,1) or g<1 or n%2:
        raise ValueError("invalid synthetic calibration")
    delta=(reading-z+n//2)%n-n//2
    return F(s*delta,n*g)
def inspect(d):
    r=[]
    for x in d["cases"]:
        c=d["profiles"].get(x["profile"])
        if c is None or x["joint"]!=c["joint"]: raise ValueError("calibration does not belong to joint")
        r.append(dict(id=x["id"],raw=x["reading"],turn=str(decode(x["reading"],c)),
                      joint=x["joint"],calibration=x["profile"]))
    return r
def load():return json.loads((P/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__":print(json.dumps(inspect(load()),indent=2))
