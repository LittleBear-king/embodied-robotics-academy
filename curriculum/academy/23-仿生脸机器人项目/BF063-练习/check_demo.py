from pathlib import Path
from fractions import Fraction as F
import itertools,json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
bad={k:"scale" for k in ("bad_scale","double_scale","one_axis","bad_mark")}
bad.update(missing_marks="missing-reference",old_scope="identity")
bad.update({k:"shell-core-domain" for k in ("overfilled","negative_wall","no_cavity")})
good={"base":(1200,F(1,4)),"all_solid":(1200,F(1)),"empty_core":(1200,F(0)),
      "other_density":(1000,F(1,4))}
if set(d["raw"])!=set(d["result"]) or set(d["result"])!=set(bad)|set(good):raise SystemExit("case set")
for k,r in bad.items():
    if d["result"][k]!=dict(status="withheld",reason=r,physics=None):raise SystemExit("gate: "+k)
# Exact integration over 1 mm cubes: point-center moments plus each cube's centroid inertia.
cells=[]
for i,j,k in itertools.product(range(40),range(30),range(20)):
    core=2<=i<38 and 2<=j<28 and 2<=k<18
    coords=(F(2*i+1-40,2),F(2*j+1-30,2),F(2*k+1-20,2))
    cells.append((core,tuple(sum(coords[j]**2 for j in range(3) if j!=a)+F(1,6)
                              for a in range(3))))
for k,(rho,f) in good.items():
    r=d["result"][k]
    if r["status"]!="ready":raise SystemExit("not ready")
    w=r["physics"]
    if list(map(F,w["size_m"]))!=[F(40,1000),F(30,1000),F(20,1000)] or (
       list(map(F,w["core_m"]))!=[F(36,1000),F(26,1000),F(16,1000)]):
        raise SystemExit("dimension")
    count=sum(c for c,_ in cells)
    m=F(rho,10**9)
    if (F(w["shell_kg"]),F(w["infill_kg"]),F(w["total_kg"]))!=(
        m*(24000-count),m*count*f,m*(24000-count+count*f)):raise SystemExit("mass: "+k)
    want=[m*sum(v[a]*(f if c else 1) for c,v in cells)/10**6 for a in range(3)]
    if list(map(F,w["inertia_kg_m2"]))!=want:raise SystemExit("moment: "+k)
print("PASS BF063: 13 synthetic cases, independent integration over 24,000 cubes")
