"""Two declared static imaginary fixture transforms with integer axes."""
from dataclasses import dataclass
from pathlib import Path
import json
P=Path(__file__).resolve().parent
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def mv(m,a):return tuple(dot(r,a) for r in m)
def tr(m):return tuple(zip(*m))
def vec(a):
    a=tuple(a)
    if len(a)!=3 or any(type(x) is not int for x in a):raise ValueError("bad vector")
    return a
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
@dataclass(frozen=True)
class T:
    source: str
    destination: str
    rows: tuple
    offset: tuple
    def __post_init__(self):
        if not self.source or not self.destination or len(self.rows)!=3:raise ValueError("bad frame or shape")
        a,b,c=map(vec,self.rows)
        if any(dot(v,v)!=1 for v in (a,b,c)) or cross(a,b)!=c:raise ValueError("improper rotation")
        vec(self.offset)
    def at(self,f,p):
        if f!=self.source:raise ValueError("wrong frame")
        return self.destination,add(mv(self.rows,vec(p)),self.offset)
    def after(self,inner):
        if inner.destination!=self.source:raise ValueError("broken chain")
        rr=tuple(tuple(dot(r,c) for c in tr(inner.rows)) for r in self.rows)
        return T(inner.source,self.destination,rr,add(mv(self.rows,inner.offset),self.offset))
    def inv(self):
        r=tr(self.rows)
        return T(self.destination,self.source,r,tuple(-x for x in mv(r,self.offset)))
def load():
    d=json.loads((P/"fixture.json").read_text(encoding="utf-8"))
    def edge(q):
        return T(q["source"],q["destination"],tuple(map(tuple,q["rows"])),tuple(q["offset"]))
    return edge(d["base_fixture"]),edge(d["fixture_tool"]),tuple(d["point"])
def report():
    x,y,p=load();z=x.after(y);b=z.at(y.source,p);back=y.inv().after(x.inv()).at(*b)
    bad=add(mv(z.rows,p),add(x.offset,y.offset))
    return dict(fixture=y.at("tool",p),base=b,tool_origin_base=z.offset,compound_rows=z.rows,
                back=back,wrong_unrotated_sum=bad)
if __name__=="__main__":print(json.dumps(report(),indent=2))
