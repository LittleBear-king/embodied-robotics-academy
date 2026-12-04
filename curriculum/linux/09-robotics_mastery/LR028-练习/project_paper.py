"""LR028 synthetic projection only; takes no images, devices, or other input."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json

ORIGINAL=(400,400,320,240)
CROPPED=(200,200,110,100)
KINDS={"original":ORIGINAL,"cropped":CROPPED}
GROUND=F(3,2)


def require(ok,why):
    if not ok:
        raise ValueError(why)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def ray(uv,k):
    u,v=uv
    fx,fy,cx,cy=k
    return F(u-cx,fx),F(v-cy,fy),F(1)


def intersect(o,d,n,g):
    numer=dot(n,o)+g
    denom=dot(n,d)
    if denom==0:
        return ("coincident" if numer==0 else "parallel"),None
    t=-F(numer,denom)
    if t<0:
        return "behind",t
    if t==0:
        return "camera_origin",None
    return "ground_conditioned",tuple(x+t*q for x,q in zip(o,d))


def ground(uv,pix_role,k_role):
    if pix_role!=k_role:
        return "role_mismatch",None
    return intersect((0,0,0),ray(uv,KINDS[k_role]),(0,1,0),-GROUND)


def project(point,k):
    # Construct normalized homogeneous detector coordinates before division.
    x,y,z=point
    require(z>0,"invalid forward witness")
    fx,fy,cx,cy=k
    return F(fx*x+cx*z,z),F(fy*y+cy*z,z)


def linear_back(uv,k,h):
    u,v=uv
    fx,fy,cx,cy=k
    z=F(fy*h,v-cy)
    return F((u-cx)*z,fx),h,z


def depth_bound(rows):
    l,h=rows
    require(l<=h,"bad row interval")
    if h<240:
        return "no_forward_intersection",None
    if l<=240:
        return "not_certified_forward_bounded",None
    return "finite",(F(600,h-240),F(600,l-240))


def report():
    p=(2,GROUND,10)
    off=(1,F(3,4),5)
    uv=project(p,ORIGINAL)
    require(uv==project(off,ORIGINAL)==(400,300),"same direction different point")
    require(ground(uv,"original","original")==("ground_conditioned",p),"base")
    cut=tuple((v-o)/2 for v,o in zip(uv,(100,40)))
    require(cut==(150,130) and ground(cut,"cropped","cropped")[1]==p,"crop K")
    require(ground(cut,"cropped","original")==("role_mismatch",None),"strict role")
    forced=ground(cut,"original","original")
    require(forced==("behind",F(-60,11)),"forced wrong intrinsics")
    require(ground((400,240),"original","original")[0]=="parallel","horizon")
    require(ground((400,220),"original","original")==("behind",-30),"rear")
    require(intersect((0,0,0),(1,0,0),(0,1,0),0)[0]=="coincident","line contained")
    bounds={str(k):depth_bound(k) for k in ((299,301),(241,242),(240,242))}
    require([v[1] for v in bounds.values()]==[(F(600,61),F(600,59)),(300,600),None],"depth bounds")
    count=0
    for x,z in product(range(-6,7),range(1,21)):
        world=(x,GROUND,z)
        uv0=project(world,ORIGINAL)
        uv1=tuple((v-o)/2 for v,o in zip(uv0,(100,40)))
        for role,pixel,k in (("original",uv0,ORIGINAL),("cropped",uv1,CROPPED)):
            solved=ground(pixel,role,role)[1]
            require(solved==world==linear_back(pixel,k,GROUND),("crosscheck",role,world))
            count+=1
    require(count==520,"finite sweep")
    near_wrong=[linear_back((400,v),(400,400,320,230),F(7,4))[2] for v in (300,280)]
    require(near_wrong==[10,14] and linear_back((400,280),ORIGINAL,GROUND)[2]==15,
            "confounded training and independent row")
    rig_front=(p[2],p[2]+3)
    require(rig_front==(10,13),"reference event placement")
    stereo=F(1,ray(uv,ORIGINAL)[0]-ray(project((1,GROUND,10),ORIGINAL),ORIGINAL)[0])
    require(stereo==10,"separate baseline witness")
    return {"known_pixel":uv,"ground":p,"off_plane_same_pixel":off,"cropped":cut,
            "forced_wrong_role":forced,"bounds":bounds,"event_world_front":rig_front,
            "confounded_depths":near_wrong,"stereo_depth":stereo,"sweep":count}


def main():
    p=ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),sort_keys=True,default=str,separators=(",",":")))


if __name__=="__main__":
    main()
