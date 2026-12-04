"""Paper-only Manhattan routing margins; not a force or hardware model."""
import argparse,csv,itertools
from pathlib import Path
POSES=tuple(itertools.product(range(4),range(3)))
ROUTES={"A":((4,3),(4,0)), "B":((1,4),(1,2))}
# abstract free length; known common reserved length
LENGTH=13
RESERVE=2
def measure(route,p):
    points=((0,0),*ROUTES[route],p)
    strokes=tuple(sum(abs(x-y) for x,y in zip(a,b)) for a,b in zip(points,points[1:]))
    return (*strokes,sum(strokes),LENGTH-RESERVE-sum(strokes))
def audit(route,visible):
    rows=[(*p,*measure(route,p)) for p in visible]
    if not rows: return "unknown",None,()
    smallest=min(r[-1] for r in rows)
    return ("complete" if set(visible)==set(POSES) else "partial",
            smallest, tuple((r[0],r[1]) for r in rows if r[-1]==smallest))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    checks=(("A_full","A",POSES),("B_full","B",POSES),
            ("A_gap","A",tuple(p for p in POSES if p!=(0,2))),
            ("B_zero","B",((3,0),)),("B_empty","B",()))
    cases,grid=[],[]
    for case,r,poses in checks:
        status,minimum,worst=audit(r,poses)
        cases.append((case,r,status,len(poses),minimum,";".join(f"{x}:{y}" for x,y in worst)))
        grid.extend((case,r,*p,*measure(r,p)) for p in poses)
    expect=[("complete",-5,"0:2"),("complete",0,"3:0"),("partial",-4,"0:1;1:2"),
            ("partial",0,"3:0"),("unknown",None,"")]
    if [(r[2],r[4],r[5]) for r in cases]!=expect: raise RuntimeError(cases)
    if out:
        out.mkdir()
        for name,h,data in (
           ("summary.csv","case,route,coverage,count,min_margin,witness",cases),
           ("grid.csv","case,route,x,y,segment1,segment2,segment3,distance,margin",grid),
           ("routes.csv","route,anchor1_x,anchor1_y,anchor2_x,anchor2_y,total_length,reserve",
             [(r,*a,*b,LENGTH,RESERVE) for r,(a,b) in ROUTES.items()])):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
    print(f"{len(checks)} cases; {len(grid)} synthetic rows; A min -5, B min 0")
if __name__=="__main__": main()
