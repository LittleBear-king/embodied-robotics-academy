"""Dimensionless frame/layout evidence, not CAD, tolerancing or product approval."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


def f(x):
    return F(str(x))


def bounds(lo,hi):
    lo,hi=f(lo),f(hi)
    if lo>hi:
        raise ValueError("unordered evidence interval")
    return lo,hi


@dataclass(frozen=True)
class Layout:
    support_a: F
    support_b: F
    force_nodes: tuple  # (station, transverse virtual load)
    available: tuple
    occupied: tuple
    center_a: tuple | None
    center_b: tuple | None


BASE=Layout(f(0),f("1.2"),((f("1.5"),f(1)),(f(".6"),f(".4"))),
            bounds("1.20","1.30"),(bounds(".45",".50"),bounds(".32",".35"),bounds(".24",".30")),
            bounds("-.006",".006"),bounds("-.010",".010"))
CAP=f(".012")  # synthetic normalized alignment budget


def reactions(config):
    a,b=config.support_a,config.support_b
    if b<=a:
        raise ValueError("distinct ordered supports required")
    force=sum(v for _,v in config.force_nodes)
    rb=sum((x-a)*v for x,v in config.force_nodes)/(b-a)
    return force-rb,rb


def reverse_reactions(config):
    a,b=config.support_a,config.support_b
    if b<=a:
        raise ValueError("distinct ordered supports required")
    force=sum(v for _,v in config.force_nodes)
    ra=sum((b-x)*v for x,v in config.force_nodes)/(b-a)
    return ra,force-ra


def clearance(config):
    return (config.available[0]-sum(stage[1] for stage in config.occupied),
            config.available[1]-sum(stage[0] for stage in config.occupied))


def clearance_corners(config):
    choices=[a-sum(parts) for a,*parts in product(config.available,*config.occupied)]
    return min(choices),max(choices)


def alignment(config):
    if config.support_b<=config.support_a:
        raise ValueError("distinct ordered supports required")
    if config.center_a is None or config.center_b is None:
        return None
    d=config.support_b-config.support_a
    v=[abs(b-a)/d for a,b in product(config.center_a,config.center_b)]
    a,b=config.center_a,config.center_b
    lower=max(f(0),a[0]-b[1],b[0]-a[1])/d
    return lower,max(v)


def classify(config):
    a,b=clearance(config)
    align=alignment(config)
    gap_state="OUTSIDE" if b<0 else "STRADDLES" if a<0 else "INSIDE"
    axis_state=("UNKNOWN" if align is None else "OUTSIDE" if align[0]>CAP else
                "STRADDLES" if align[1]>CAP else "INSIDE")
    return gap_state,axis_state


def verify():
    raw=replace(BASE,force_nodes=((f("1.5"),f(1)),))
    assert reactions(raw)==reverse_reactions(raw)==(f("-.25"),f("1.25"))
    assert reactions(BASE)==reverse_reactions(BASE)==(f("-.05"),f("1.45"))
    wider=replace(BASE,support_b=f("1.5"))
    assert reactions(wider)==reverse_reactions(wider)==(f(".24"),f("1.16"))
    assert clearance(BASE)==clearance_corners(BASE)==(f(".05"),f(".29"))
    marginal=replace(BASE,available=bounds("1.10","1.30"))
    assert clearance(marginal)==clearance_corners(marginal)==(f("-.05"),f(".29"))
    assert alignment(BASE)==(f(0),F(1,75))
    better=replace(BASE,center_b=bounds("-.006",".006"))
    assert classify(BASE)==("INSIDE","STRADDLES")
    assert classify(marginal)==("STRADDLES","STRADDLES")
    assert classify(better)==("INSIDE","INSIDE")
    apart=replace(BASE,center_b=bounds(".03",".04"))
    assert classify(apart)==("INSIDE","OUTSIDE")
    unknown=replace(BASE,center_b=None)
    assert classify(unknown)==("INSIDE","UNKNOWN")
    for layout in (BASE,raw,wider):
        aa,bb=reactions(layout)
        assert aa+bb==sum(v for _,v in layout.force_nodes)
        assert (aa*layout.support_a+bb*layout.support_b
                ==sum(x*v for x,v in layout.force_nodes))
    moved=replace(BASE,center_a=tuple(z+1 for z in BASE.center_a),
                  center_b=tuple(z+1 for z in BASE.center_b))
    assert alignment(moved)==alignment(BASE)
    try:
        reactions(replace(BASE,support_b=BASE.support_a))
    except ValueError:
        pass
    else:
        raise AssertionError("zero distance was accepted")
    return raw,wider,marginal,better,apart,unknown


if __name__=="__main__":
    raw,wider,marginal,better,apart,unknown=verify()
    print("PASS: independent two-origin moment equilibrium, interval corners and evidence states")
    for label,c in (("baseline",BASE),("tip only",raw),("wider supports",wider),
                    ("marginal package",marginal),("shared-center evidence",better),
                    ("separated-center evidence",apart),("missing datum",unknown)):
        print(label,"reactions",tuple(map(str,reactions(c))),"clearance",tuple(map(str,clearance(c))),
              "one-plane axis slope",alignment(c),classify(c))
    print("TEACHING ONLY: no dimensions, fit, hardware or fabrication approval.")
