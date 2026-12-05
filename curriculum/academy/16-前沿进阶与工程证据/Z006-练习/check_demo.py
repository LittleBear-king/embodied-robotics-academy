"""Independent exact oracle: fixed hand-reduced rows and circle dot products."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

def expect(flag,message):
    if not flag:
        raise ValueError(message)

def strings(t):
    return [str(x) for x in t]

def linear(ident,q,v,h,j,r,ar,status):
    return dict(id=ident,system="affine",q=strings(q),v=strings(v),position=strings(h),
                tangent=strings(j),rank=r,augmented=ar,dimension=None if r!=ar else 3-r,status=status)

def rays(ident,mode,v,k,accept):
    return dict(id=ident,system=mode,q=["0","0","0"],v=strings(v),position=["0"],
            tangent=["0"],rank=0,dimension=2 if mode=="square" else None,linear_nullity=3,
            ray_degree=2,ray_coefficient=str(k),status="ray_feasible" if accept else "ray_conflict")

def calc():
    q=(1,2,3); v=(-1,1,1); z=(0,0)
    cards=[
       linear("two_rows",q,v,z,z,2,2,"regular"),
       linear("duplicate",q,v,(0,0,0),(0,0,0),2,2,"regular"),
       linear("conflict",q,v,(0,0,-1),(0,0,0),2,3,"inconsistent_system"),
       linear("off_manifold",(1,2,4),v,(0,1),z,2,2,"off_manifold"),
       linear("bad_velocity",q,(0,1,1),z,(1,0),2,2,"not_tangent"),
       linear("anchored",q,(0,0,0),(0,0,0),(0,0,0),3,3,"regular"),
    ]
    for c in cards:
        x,y,w=map(Q,c["q"]); a,b,g=map(Q,c["v"])
        expect((x+y-3,w-y-1)==tuple(map(Q,c["position"][:2])),"affine component check")
        expect((a+b,g-b)==tuple(map(Q,c["tangent"][:2])),"affine velocity check")
    for ident,a,ar,trial,stat in [
      ("circle_correct",(-3,-4,0),0,["1/4","0"],"regular"),
      ("circle_bad_accel",(0,0,0),50,None,"curvature_residual")]:
        c=dict(id=ident,system="circle",q=["3","4","0"],v=["4","-3","0"],a=strings(a),
               position=["0","0"],tangent=["0","0"],acceleration=[str(ar),"0"],
               rank=2,dimension=1,trial=trial,status=stat)
        expect(3*a[0]+4*a[1]+25==Q(ar,2),"curvature witness")
        if trial:
            expect(Q(34,10)**2+Q(37,10)**2-25==Q(trial[0]),"chord witness")
        cards.append(c)
    cards.extend([
        rays("square_conflict","square",(1,0,0),1,False),
        rays("cross_ray_x","cross",(1,0,0),0,True),
        rays("cross_ray_y","cross",(0,1,0),0,True),
        rays("cross_ray_sum","cross",(1,1,0),1,False),
    ])
    t=Q(1,100)
    for c in cards[-4:]:
        a,b,_=map(Q,c["v"])
        start=(t*a)**2 if c["system"]=="square" else (t*a)*(t*b)
        expect(start==Q(c["ray_coefficient"])*t*t,"finite ray witness")
    return dict(schema="Z006-paper-constraints-v1",units="normalized_paper_coordinates",cards=cards)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    expected=(json.dumps(calc(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    expect(ap.parse_args().report.read_bytes()==expected,"hand-reduced paper oracle mismatch")
    print("Z006: twelve cards agree with independent hand reduction and ray tests")

if __name__=="__main__":
    main()
