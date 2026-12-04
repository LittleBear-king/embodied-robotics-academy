import json,sys
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")
def read(name):return json.loads((p/(name+".json")).read_text())
g,b,k=map(read,("geometry","blank_review","key_internal"))
expected={"K7":(2,0,0,4),"N4":(2,2,0,8),"P2":(2,0,1,4),
          "R8":(2,2,1,8),"T5":(4,0,0,16)}
if set(expected)!=set(g["items"]) or set(expected)!=set(k["evidence"]):
    raise SystemExit("case identity")
if set(g)!=set(("source","items","reference")) or set(b)!=set(("valid","recorded_reviews","forms")) or b["recorded_reviews"]!=0:
    raise SystemExit("public envelope or invented review")
for code,(u,x,c,s) in expected.items():
    v=g["items"][code]
    a=g["reference"]
    dy=[v[q][1]-a[q][1] for q in ("left","right")]
    dx=[(v[q][0]-a[q][0])*s for q,s in (("left",-1),("right",1))]
    cy=[v[q][1]-a[q][1] for q in ("cheek_left","cheek_right")]
    p2=[sum((v[q][i]-a[q][i])**2 for i in range(2)) for q in ("left","right")]
    if (dy,dx,cy,p2)!=([u]*2,[x]*2,[c]*2,[s]*2):
        raise SystemExit("geometric expectation: "+code)
    if k["evidence"][code]!=dict(up=dy,out=dx,cheek=cy,corner_distance_squared=p2):
        raise SystemExit("unreconciled key: "+code)
pairs=[["K7","N4"],["K7","P2"],["N4","R8"],["P2","R8"],["T5","R8"]]
if set(b["forms"])!={"form-A","form-B"} or k["pairs"]!=pairs:
    raise SystemExit("pair list")
for form,order in [("form-A",pairs),("form-B",[r[::-1] for r in pairs[::-1]])]:
    if b["forms"][form]!=[
       dict(items=ab,amplitude=None,naturalness=None,notes=None) for ab in order]:
        raise SystemExit("blank or counterbalance: "+form)
print("PASS BF052: five synthetic geometries, five matched pairs in two blank orders")
