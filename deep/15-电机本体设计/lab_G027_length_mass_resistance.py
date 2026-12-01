from dataclasses import dataclass, replace
from math import isclose, isfinite

def near(x,y):
    assert isclose(x,y,rel_tol=0,abs_tol=1e-11),(x,y)

RHO20=0.01724       # reference ohm*mm^2/m for this synthetic model
DENSITY=8.96        # g/cm^3, assumed for exercise
ALPHA=0.00393       # 1/K at reference 20 C


@dataclass(frozen=True)
class Block:
    n: int
    leg_one_mm: float
    leg_two_mm: float
    end_left_mm: float
    end_right_mm: float


@dataclass(frozen=True)
class Coil:
    turns: tuple
    copper_mm2: float
    lead_left_mm: float
    lead_right_mm: float
    temperature: float


@dataclass(frozen=True)
class CoilData:
    n: int
    mean_turn_mm: float
    active_m: float
    end_left_m: float
    end_right_m: float
    lead_m: float
    length_m: float
    mass_g: float
    resistance: float
    end_ratio: float


@dataclass(frozen=True)
class Phase:
    path_turns: tuple
    path_r: tuple
    total_length: float
    mass_g: float
    r: float


BASE=Coil((Block(30,26,26,18,22),),.2,20,20,20)
SERIES=((0,1,2,3),)
TWO=((0,1),(2,3))
PAR=((0,),(1,),(2,),(3,))


def coil_data(c):
    fact=1+ALPHA*(c.temperature-20)
    if not all(isfinite(x) for x in (c.copper_mm2,c.lead_left_mm,c.lead_right_mm,fact)) or min(c.copper_mm2,fact)<=0:
        raise ValueError("invalid model input")
    if min(c.lead_left_mm,c.lead_right_mm)<0 or not c.turns:
        raise ValueError("missing turns or negative lead")
    for b in c.turns:
        if type(b.n) is not int or b.n<=0 or any(not isfinite(x) or x<=0 for x in tuple(vars(b).values())[1:]):
            raise ValueError("invalid turn block")
    n=sum(b.n for b in c.turns)
    active=sum(b.n*(b.leg_one_mm+b.leg_two_mm) for b in c.turns)/1000
    left=sum(b.n*b.end_left_mm for b in c.turns)/1000
    right=sum(b.n*b.end_right_mm for b in c.turns)/1000
    lead=(c.lead_left_mm+c.lead_right_mm)/1000
    length=active+left+right+lead
    # mm^2*m equals cm^3 numerically.
    return CoilData(n,1000*(length-lead)/n,active,left,right,lead,length,
                    DENSITY*c.copper_mm2*length,RHO20*fact*length/c.copper_mm2,
                    (left+right)/length)


def phase(coils,paths):
    data=tuple(map(coil_data,coils))
    ids=[i for p in paths for i in p]
    if not paths or any(not p for p in paths) or sorted(ids)!=list(range(len(data))):
        raise ValueError("each coil must be present exactly once")
    turns=tuple(sum(data[i].n for i in p) for p in paths)
    r=tuple(sum(data[i].resistance for i in p) for p in paths)
    return Phase(turns,r,sum(x.length_m for x in data),sum(x.mass_g for x in data),1/sum(1/x for x in r))


def share(p,i):
    return tuple(i*p.r/x for x in p.path_r)


def report():
    print("baseline coil:",coil_data(BASE))
    for name,paths in (("four in series",SERIES),("two series by two parallel",TWO),("four parallel",PAR)):
        print(name,phase((BASE,)*4,paths))
    base=phase((BASE,)*4,SERIES)
    hot=phase((replace(BASE,temperature=80),)*4,SERIES)
    print("R_20 / R_80:",base.r,hot.r)
    biased=phase((replace(BASE,temperature=80),replace(BASE,temperature=80),BASE,BASE),TWO)
    print("6 A division, hot/cold and parallel R:",share(biased,6),biased.r)


def test():
    a=coil_data(BASE)
    assert a.n==30
    near(a.mean_turn_mm,92)
    near(a.active_m,1.56)
    near(a.end_left_m,.54)
    near(a.end_right_m,.66)
    near(a.lead_m,.04)
    near(a.length_m,2.8)
    near(a.mass_g,5.0176)
    near(a.resistance,.24136)
    near(a.end_ratio,3/7)
    for paths,r,turns in ((SERIES,.96544,(120,)),(TWO,.24136,(60,60)),(PAR,.06034,(30,30,30,30))):
        p=phase((BASE,)*4,paths)
        near(p.r,r); near(p.mass_g,20.0704); near(p.total_length,11.2)
        assert p.path_turns==turns
    s=phase((BASE,)*4,SERIES)
    p=phase((BASE,)*4,TWO)
    near(9*s.r,36*p.r)
    near(2*s.r,1.93088)
    near(2*s.r/3,.6436266666666667)
    hot=phase((replace(BASE,temperature=80),)*4,SERIES)
    near(hot.r/s.r,1.2358)
    near(hot.mass_g,s.mass_g)
    nx=phase((replace(BASE,temperature=80),replace(BASE,temperature=80),BASE,BASE),TWO)
    i=share(nx,6)
    near(sum(i),6)
    near(sum(x*x*r for x,r in zip(i,nx.path_r)),36*nx.r)
    assert i[0]<3<i[1]
    mixed=replace(BASE,turns=(Block(10,26,26,14,18),Block(10,26,26,18,22),Block(10,26,26,22,26)))
    near(coil_data(mixed).resistance,a.resistance)
    near(coil_data(mixed).mean_turn_mm,92)
    near(coil_data(mixed).mass_g,a.mass_g)
    try: phase((BASE,)*4,((0,1),(1,3)))
    except ValueError: pass
    else: raise AssertionError('invalid path partition accepted')
    shorter=coil_data(replace(BASE,turns=(Block(30,26,26,18,20),)))
    near(shorter.length_m,2.74)
    near(a.mass_g-shorter.mass_g,.10752)
    near(a.resistance-shorter.resistance,.005172)
    near(coil_data(replace(BASE,lead_left_mm=30)).mean_turn_mm,92)
    near(coil_data(replace(BASE,lead_left_mm=30)).length_m,2.81)
    near(RHO20*(1/.1+1/.3),.22986666666666667)
    near(RHO20*2/.2,.1724)
    near(a.resistance+RHO20*1.2/.2*ALPHA*60,.265751152)
    print("PASS | length, end share, mass, series/parallel, line DC, temperature and current division")

if __name__=='__main__':
    test()
    report()
