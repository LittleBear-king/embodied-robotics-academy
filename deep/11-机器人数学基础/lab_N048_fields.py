"""Synthetic field flux and circulation; exact standard-library arithmetic."""
from fractions import Fraction as F

def expand(x,y): return 2*x,y
def rotate(x,y): return -2*y,2*x
def shear(x,y): return 3*y,0
def uniform(x,y): return 7,-4
def nonlinear(x,y): return x*x*y,x*y*y

def add(a,b): return tuple(x+y for x,y in zip(a,b,strict=True))
def dot(a,b): return sum(x*y for x,y in zip(a,b,strict=True))

def estimate(fn,p,h):
    x,y=p
    dx=[F(a-b)/(2*h) for a,b in zip(fn(x+h,y),fn(x-h,y),strict=True)]
    dy=[F(a-b)/(2*h) for a,b in zip(fn(x,y+h),fn(x,y-h),strict=True)]
    return dx[0]+dy[1],dx[1]-dy[0]

def boundary(fn, corners):
    circulation=flux=F(0)
    for a,b in zip(corners,corners[1:]+corners[:1],strict=True):
        dx,dy=b[0]-a[0],b[1]-a[1]
        avg=tuple(F(x)/2 for x in add(fn(*a),fn(*b)))
        circulation+=dot(avg,(dx,dy))
        flux+=dot(avg,(dy,-dx))
    return flux,circulation

def run():
    p=(F(3,4),F(-1,2))
    for field,want in [(expand,(3,0)),(rotate,(0,4)),(shear,(0,-3)),(uniform,(0,0))]:
        for h in [F(1,4),F(1,8),F(1,16)]:
            assert estimate(field,p,h)==want
    print("PASS independent component samples and hand signs")
    ccw=[(-1,1),(2,1),(2,3),(-1,3)]
    assert boundary(expand,ccw)==(18,0)
    assert boundary(rotate,ccw)==(0,24)
    assert boundary(shear,ccw)==(0,-18)
    assert boundary(uniform,ccw)==(0,0)
    print("PASS independent exact rectangular boundary integrals")
    cw=ccw[::-1]
    ex=lambda x,y:add(expand(x,y),rotate(x,y))
    assert boundary(ex,ccw)==(18,24)
    assert boundary(ex,cw)==(-18,-24)
    raw_clockwise_flux=boundary(ex,cw)[0]
    assert -raw_clockwise_flux==18
    print("PASS circulation depends on orientation; outward normals do not")
    x,y=p
    for h in [F(1,4),F(1,8)]:
        sq=[(x-h,y-h),(x+h,y-h),(x+h,y+h),(x-h,y+h)]
        area=4*h*h
        assert estimate(nonlinear,p,h)==(-F(3,2),F(-5,16))
        flux,circ=boundary(nonlinear,sq)
        # Bilinear divergence: boundary trapezoids are exact for the normals.
        assert flux/area==-F(3,2)
        # For circulation, the tangent component is quadratic along each edge.
        # Here its opposite-edge trapezoid errors cancel.
        assert circ/area==-F(5,16)
    print("PASS small boxes and derivatives at a non-constant field")
    assert rotate(0,0)==(0,0) and estimate(rotate,(0,0),F(1,8))==(0,4)
    assert uniform(0,0)!=(0,0) and estimate(uniform,(0,0),F(1,8))==(0,0)
    print("PASS local derivatives are not the speed at the point")
    assert shear(2,1)==(3,0) and shear(5,1)==(3,0)
    mirror=lambda x,y: (-rotate(-x,y)[0],rotate(-x,y)[1])
    assert estimate(mirror,p,F(1,8))==(0,-4)
    print("PASS straight shear streamlines and reflected curl sign")
if __name__=="__main__":
    run()

