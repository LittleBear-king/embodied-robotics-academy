"""Hand-reduced reference table plus independent vertical/horizontal arm balance."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

O=[0,0]
B=[4,0]
E=['5','-18','-34']
R=['-5','18','34']
Z=['0','0','0']

def row(at,components):
    return dict(at=at,components=components)

def fix(w):
    return [row(O,w)]

def make(ident,kind,ext,req,reactions=None,origin=O,target=Z,status="unique",free=None,evidence=None):
    return dict(id=ident,kind=kind,origin=origin,external=ext,required=req,target=target,status=status,
                free_dimension=free,evidence=evidence or [],algebraic_reactions=reactions or [],
                closure=None if reactions is None else Z)

def expect(ok,reason):
    if not ok:
        raise ValueError(reason)

def oracle():
    fam=[[['-5','18','34'],['0','0','0']],[['-7','17','33'],['2','1','-3']]]
    cards=[
    make("fixed_main","fixed",E,R,fix(R)),
    make("fixed_shifted_reference","fixed",['5','-18','-26'],['-5','18','26'],fix(R),origin=[1,-2]),
    make("pin_missing_moment","pin",E,R,status="inconsistent",evidence=["34"]),
    make("pin_balanced_couple","pin",['5','-18','0'],['-5','18','0'],fix(['-5','18','0'])),
    make("pin_and_vertical","pin_and_vertical",E,R,[row(O,['-5','19/2','0']),row(B,['0','17/2','0'])]),
    make("vertical_requires_pull","pin_and_vertical",['5','-18','4'],['-5','18','-4'],
         [row(O,['-5','19','0']),row(B,['0','-1','0'])],status="inadmissible_unilateral",evidence=["-1"]),
    make("two_fixed","two_fixed",E,R,status="nonunique",free=3,evidence=fam),
    make("pure_couple","fixed",['0','0','-8'],['0','0','8'],fix(['0','0','8'])),
    make("prescribed_momentum_rate","fixed",E,['-2','16','43'],fix(['-2','16','43']),target=['3','-2','9']),
    ]
    a,b,c=map(Q,fam[1][0]); u,v,w=map(Q,fam[1][1])
    expect((a+u,b+v,c+4*v+w)==tuple(map(Q,R)),"family second witness")
    expect(fam[0]!=fam[1],"distinct witness")
    for k,card in enumerate(cards):
        x,y=card["origin"]
        # The vertical load has horizontal lever arm and the horizontal load
        # has vertical lever arm. In the pure-couple case the two arms differ.
        couple = [7,7,7,41,7,45,7,0,7][k]
        load = (0,0,4*((1-x)-(3-x))) if k==7 else (5,-18,-18*(2-x)-5*(1-y)+couple)
        expect(tuple(map(Q,card["external"]))==load,"load arms")
        if not card["algebraic_reactions"]:
            continue
        fx=fy=hz=Q(0)
        for r in card["algebraic_reactions"]:
            x_r,y_r=r["at"]
            h,v,c=map(Q,r["components"])
            fx+=h; fy+=v; hz+=c+v*(x_r-x)-h*(y_r-y)
        expect((fx,fy,hz)==tuple(map(Q,card["required"])),"reaction arms")
        expect(tuple(s+l for s,l in zip((fx,fy,hz),load))==tuple(map(Q,card["target"])),"balance")
    return dict(schema="Z005-paper-support-v1",length_unit="m",force_unit="N",moment_unit="N m",cards=cards)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    output=json.dumps(oracle(),sort_keys=True,indent=2)+"\n"
    expect(ap.parse_args().report.read_bytes()==output.encode("utf-8"),"paper witness mismatch")
    print("Z005: nine paper cards agree with independent directional lever arms")

if __name__=="__main__":
    main()
