import json
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","counts","anchors","rows"} and d["version"]=="Z088.paper.1","root")
    need(len(d["rows"])==576,"length")
    need(d["counts"]==dict(wrong_era=288,wrong_id=144,bad_axis=72,line=24,mirror=24,recover=24),"hand counts")
    need(d["anchors"]==dict(world=["-1","0"],side="10",shift_all=["-1","3"],
                             shift_probe=["-3/5","4/5"],mirror="mirror"),"hand anchors")
    for i,(base,a,q,wit,era,ok,bad) in enumerate(product(
            ((5,0),(3,4),(-4,3)),((0,0),(2,-1)),((0,0),(1,2),(-1,3),(4,0)),
            ("good","line","mirror"),(False,True),(False,True),(False,True))):
        r=d["rows"][i]
        need(type(r) is list and len(r)==12,f"row {i} shape")
        need(all(type(v) is bool for v in r[4:7]),f"row {i} bool")
        need(r[:7]==[list(base),list(a),list(q),wit,era,ok,bad],f"row {i} identifiers")
        dx,dy=base
        b=(a[0]+(not bad)*dx,a[1]+(not bad)*dy)
        need(r[7]==list(b),f"row {i} B")
        need(all(type(t) is str for pt in r[8:10] for t in pt),f"row {i} fraction types")
        c,p=tuple(map(F,r[8])),tuple(map(F,r[9]))
        c0=(c[0]-a[0],c[1]-a[1])
        p0=(p[0]-a[0],p[1]-a[1])
        # Recover coefficients by Cramer's rule with unnormalized integer columns.
        sidecol=(-dy,dx)
        area=cross(base,sidecol)
        def local(v):
            return (5*cross(v,sidecol)/F(area),5*cross(base,v)/F(area))
        need(local(c0)==(1,{"good":2,"line":0,"mirror":-2}[wit]),f"row {i} C")
        need(local(p0)==q,f"row {i} P")
        need(r[8:10]==[[str(x) for x in pt] for pt in (c,p)],f"row {i} encoding")
        side=cross((b[0]-a[0],b[1]-a[1]),c0)
        labels=("wrong_era","wrong_id","bad_axis","line","mirror","recover")
        status=labels[(not era,not ok,b==a,side==0,side<0,True).index(True)]
        want=[str(x) for x in local(p0)] if status=="recover" else None
        need(r[10:]==[status,want],f"row {i} release")
    print("Z088: independently verified 576 rows, 24 released, with Cramer and area anchors")

if __name__=="__main__":
    main()
