from dataclasses import dataclass, replace
from math import floor, isclose, isfinite, pi

TOL = 1e-10


def check(actual, expected):
    assert isclose(actual, expected, rel_tol=0, abs_tol=TOL),(actual, expected)


@dataclass(frozen=True)
class Slot:
    width: float
    height: float
    liner_t: float
    closure_h: float
    reserve: float
    neck: float
    edge_clearance: float


@dataclass(frozen=True)
class Wire:
    bare: float
    enamel_radial: float
    pack_gap: float


@dataclass(frozen=True)
class Budget:
    gross: float
    liner: float
    closure: float
    reserve: float
    usable: float
    copper: float
    enamel: float
    covered: float
    cols: int
    rows: int
    grid: int
    free_mouth: float
    width_need: float
    path_margin: float
    area_pass: bool
    grid_pass: bool
    path_pass: bool


NOM=Slot(5,8,.25,1,2,1.85,.1)
LOW=Slot(4.9,7.9,.30,1.1,2.2,1.8,.1)
WIRE=Wire(.60,.05,.08)
THICK=Wire(.62,.06,.08)


def budget(s,w,n,lanes):
    if not all(isfinite(v) and v>=0 for v in (*vars(s).values(),*vars(w).values())):
        raise ValueError("non-finite or negative length, clearance or area")
    if not isinstance(n,int) or not isinstance(lanes,int) or not 0<=lanes<=n or (n>0 and lanes==0):
        raise ValueError("invalid conductor or pass count")
    inner_w=s.width-2*s.liner_t
    inner_h=s.height-s.liner_t
    h=inner_h-s.closure_h
    neck=s.neck-2*s.liner_t
    if min(inner_w,h,neck,w.bare)<=0 or s.reserve>=inner_w*h:
        raise ValueError("nonpositive clear section")
    b=inner_w-s.reserve/h
    outer=w.bare+2*w.enamel_radial
    pitch=outer+w.pack_gap
    cols=floor(b/pitch+TOL)
    rows=floor(h/pitch+TOL)
    gross=s.width*s.height
    copper=n*pi*(w.bare/2)**2
    covered=n*pi*(outer/2)**2
    usable=b*h
    need=lanes*outer+2*s.edge_clearance if lanes else 0.0
    return Budget(gross,gross-inner_w*inner_h,inner_w*s.closure_h,s.reserve,usable,
                  copper,covered-copper,covered,cols,rows,cols*rows,neck,need,neck-need,
                  covered<=usable+TOL,n<=cols*rows,need<=neck+TOL)


def report():
    for tag,slot,wire,n,lane in (("nom-36-1",NOM,WIRE,36,1),
                                 ("nom-48-2",NOM,WIRE,48,2),
                                 ("corner-36-1",LOW,THICK,36,1),
                                 ("narrow-36-1",replace(NOM,neck=1.3),WIRE,36,1)):
        r=budget(slot,wire,n,lane)
        print(f"{tag}: gross={r.gross:.3f}, usable={r.usable:.3f}, copper={r.copper:.6f},"
              f" enamel={r.enamel:.6f}, covered={r.covered:.6f},"
              f" gross_fill={r.copper/r.gross:.6f}, used={r.covered/r.usable:.6f}")
        print(f"  grid={r.cols}x{r.rows}; mouth margin={r.path_margin:+.3f};"
              f" area/grid/path={r.area_pass}/{r.grid_pass}/{r.path_pass}")


def test():
    a=budget(NOM, WIRE, 36, 1)
    check(a.gross,40)
    check(a.liner,5.125)
    check(a.closure,4.5)
    check(a.reserve,2)
    check(a.usable,28.375)
    check(a.copper,36*pi*0.3**2)
    check(a.enamel,36*pi*(0.35**2-0.3**2))
    check(a.covered,36*pi*0.35**2)
    check(a.free_mouth,1.35)
    check(a.width_need,0.9)
    check(a.path_margin,0.45)
    assert (a.cols,a.rows,a.grid)==(5,8,40)
    assert a.area_pass and a.grid_pass and a.path_pass
    b=budget(NOM,WIRE,48,2)
    assert b.area_pass and not b.grid_pass and not b.path_pass
    check(b.width_need,1.6)
    check(b.path_margin,-0.25)
    c=budget(LOW,THICK,36,1)
    check(c.usable,25.75)
    check(c.path_margin,0.26)
    assert c.grid==28 and c.area_pass and not c.grid_pass and c.path_pass
    d=budget(replace(NOM,neck=1.3),WIRE,36,1)
    assert d.usable==a.usable and d.grid==a.grid and d.area_pass and not d.path_pass
    check(d.path_margin,-0.1)
    assert budget(NOM,replace(WIRE,pack_gap=0),48,1).grid==54
    assert budget(NOM,WIRE,0,0).width_need==0
    for slot,wire,n,lane in ((replace(NOM,width=.3),WIRE,1,1),(NOM,WIRE,-1,1),
                            (NOM,replace(WIRE,enamel_radial=-.01),1,1),
                            (NOM,WIRE,1,2),(replace(NOM,reserve=40),WIRE,1,1)):
        try:
            budget(slot,wire,n,lane)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid educational input was accepted")
    only_enamel=budget(NOM,replace(WIRE,enamel_radial=.07),36,1)
    check(only_enamel.copper,a.copper)
    check(only_enamel.covered,c.covered)
    check(only_enamel.path_margin,.41)
    assert only_enamel.grid==a.grid and only_enamel.grid!=c.grid
    for tag,slot,wire,n,lane in (("a",NOM,WIRE,36,1),("b",NOM,WIRE,48,2),("c",LOW,THICK,36,1)):
        r=budget(slot,wire,n,lane)
        check(r.gross,r.liner+r.closure+r.reserve+r.usable)
        check(r.covered,r.copper+r.enamel)
    print("PASS | units and area balance, bottleneck, discrete packing, tolerance corner and invalid input")


if __name__=="__main__":
    test()
    report()
