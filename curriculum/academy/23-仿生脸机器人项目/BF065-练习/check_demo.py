from pathlib import Path
from fractions import Fraction as F
import json,sys,xml.etree.ElementTree as ET
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")
d=json.loads((p/"report.json").read_text())
w=lambda a,b,o,s:dict(touch=[a,b],overlap=o,sampled=s)
u={"upper":w("5/12","7/12",True,[])}
f={"upper":w("5/12","7/12",True,["1/2"])}
E={"hole":(u,{}),"covered":(u,u),"covered_filtered":(u,None),"sampled_hit":(f,f),
   "tangent":({"upper":w("5/12","7/12",False,[])},{}),"miss":({},{}),
   "overconservative":({},{"large":w("3/8","5/8",True,[])}),"reverse":(u,{}),
   "unknown_shell":(None,{}),"stationary_inside":({"upper":w("0","1",True,["0","1/2","1"])},{})}
if set(d["raw"])!=set(d["result"]) or set(d["result"])!=set(E)|{"bad_scope"}:raise SystemExit("case keys")
if d["result"]["bad_scope"]!=dict(state="unknown",reason="scope"):raise SystemExit("scope")
for k,(s,q) in E.items():
    r=d["raw"][k];o=d["result"][k]
    if o!=dict(state="report",reason=None,shell=s,proxy=q):raise SystemExit("fixed witness: "+k)
    hx,hy=map(F,r["probe"]);a,b,y=map(F,r["path"])
    # Independent direct rectangle-overlap test at 97 fractions includes all fixture edges.
    for label,ranges in (("shell",s),("proxy",q)):
        if ranges is None:continue
        for n,rect in r[label].items():
            l,z,bot,top=map(F,rect)
            for j in range(97):
                t=F(j,96);x=(1-t)*a+t*b
                h=min(x+hx,z)-max(x-hx,l)
                g=min(y+hy,top)-max(y-hy,bot)
                expected=ranges.get(n)
                test=bool(expected and F(expected["touch"][0])<=t<=F(expected["touch"][1]))
                if (h>=0 and g>=0)!=test:raise SystemExit("swept interval: "+k)
            if (any(min((1-F(j,96))*a+F(j,96)*b+hx,z)-max((1-F(j,96))*a+F(j,96)*b-hx,l)>0 and
                    min(y+hy,top)-max(y-hy,bot)>0 for j in range(97)))!=bool(ranges.get(n,{}).get("overlap")):
                raise SystemExit("strict overlap: "+k)
v=p/"coverage.svg"
if v.exists():
    root=ET.parse(v).getroot()
    coords=[(n.get("x"),n.get("y"),n.get("width"),n.get("height")) for n in root if n.tag.endswith("rect")]
    for xywh in [("290","170","60","120"),("305","50","30","120"),("305","95","30","30")]:
        if xywh not in coords:raise SystemExit("map geometry")
print("PASS BF065: 11 synthetic cases, 97-point independent audit, optional coverage map")
