from fractions import Fraction as Q
from itertools import product

def image(p,b):
    x,y,z=p
    return Q(x-b,z),Q(y,z)

def h_transfer(uv,b,z0):
    u,v=uv
    return u-Q(b,z0),v

def reconstruct(uv,z0):
    u,v=uv
    return u*z0,v*z0,z0

def triangulate(l,r,b):
    u,v=l
    ur,vr=r
    d=u-ur
    if not b or not d or v!=vr:
        return None
    z=b/d
    return (u*z,v*z,z) if z>0 else None

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    p=(2,1,4)
    l=image(p,0); r=image(p,2)
    need((l,r),((Q(1,2),Q(1,4)),(Q(0),Q(1,4))))
    need(reconstruct(l,8),(4,2,8))
    need(image(reconstruct(l,8),0),l)
    need(h_transfer(l,2,8),(Q(1,4),Q(1,4)))
    need(triangulate(l,r,2),p)
    need(image((4,2,8),0),image((2,1,4),0))
    need(triangulate(l,l,2),None)
    need(triangulate(l,(Q(3,4),Q(1,4)),2),None)
    need(h_transfer(l,0,8),l)
    count=0
    for x,y,z,z0,b in product(range(-3,4),range(-2,3),range(1,9),range(1,9),range(-3,4)):
        p=(x,y,z); l=image(p,0); r=image(p,b)
        pred=h_transfer(l,b,z0)
        need(pred,image(reconstruct(l,z0),b))
        need(r[0]-pred[0],b*(Q(1,z0)-Q(1,z)))
        need(triangulate(l,r,b),p if b else None)
        count+=1
    need(count,15680)
    print("9 anchors; 15680 cases: planar map == ray-plane then projection")
    print("same left pixel: (2,1,4)/(4,2,8); right residual -1/4; stereo recovers (2,1,4) if b=2")
if __name__=="__main__":
    main()
