"""Offline min/max freeze: three finite scalar features; statistics from train only."""
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path
import json
P=Path(__file__).resolve().parent
def check(row,n):
    if len(row)!=n or any(type(x) is not int for x in row):raise ValueError("expected complete integer row")
@dataclass(frozen=True)
class Scale:
    names:tuple
    low:tuple
    high:tuple
    def apply(self,names,row):
        if tuple(names)!=self.names:raise ValueError("feature order matches training only")
        check(row,len(self.names))
        out=[]; flags=[]
        for col,x,lo,hi in zip(self.names,row,self.low,self.high):
            if lo==hi:
                if x!=lo: flags.append("constant_drift:"+col)
                out.append(F(0))
            else:
                if not lo<=x<=hi:flags.append("out_of_train_range:"+col)
                out.append((F(x)-lo)/(hi-lo))
        return tuple(out),tuple(flags)
def fit(names,rows):
    names=tuple(names); rows=list(rows)
    if not names or len(set(names))!=len(names) or not rows:raise ValueError("features and training rows required")
    for row in rows:check(row,len(names))
    columns=tuple(zip(*rows))
    return Scale(names,tuple(map(min,columns)),tuple(map(max,columns)))
def load():
    return json.loads((P/"fixture.json").read_text(encoding="utf8"))
def evaluate(d):
    m=fit(d["features"],d["train"])
    return {"low":m.low,"high":m.high,
            "train":[[list(map(str,v)),list(f)] for v,f in (m.apply(d["features"],x) for x in d["train"])],
            "test":[[list(map(str,v)),list(f)] for v,f in (m.apply(d["features"],x) for x in d["test"])]}
if __name__=="__main__": print(json.dumps(evaluate(load()),indent=2))
