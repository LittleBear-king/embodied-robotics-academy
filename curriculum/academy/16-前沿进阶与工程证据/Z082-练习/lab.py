from fractions import Fraction as F
from pathlib import Path
from itertools import product
from hashlib import sha256
import json
import sys


def densities(t,core_mass,outer_mass,core_vol,outer_vol):
    return (t/core_mass,t/core_vol,t/outer_mass,t/outer_vol)


def grid():
    for m,v,t,p,q,z in product(range(1,5),range(1,5),range(1,5),range(3),range(3),(F(1),F(3,2))):
        a=densities(F(t),m,m+p,v,v+q)
        b=densities(z*t,m,m+q,v,v+p)
        cmp=lambda x,y:(x>y)-(x<y)
        yield (*a,*b,*(cmp(x,y) for x,y in zip(a,b)))


def main():
    out=Path(sys.argv[1]);out.mkdir()
    rows=list(grid())
    a=densities(F(8),4,8,3,6); b=densities(F(9),5,6,2,5)
    form=lambda s:list(map(str,s))
    turns=(F(2),F(3))
    cases=dict(schema="Z082-paper-v1",densities=[form(a),form(b)],
        bounds=[form((F(15,2)/F(17,4),F(17,2)/F(15,4))),
                form((F(17,2)/F(21,4),F(19,2)/F(19,4)))],
        envelopes=[form((3,2,1)),form((F(5,2),2,1))],fits_length=[False,True],
        ratios=form(turns),ideal_torque=form(2*r for r in turns),ideal_speed=form(6/r for r in turns),
        equal_power=form(2*r*6/r for r in turns),rms_squared=form((F(144,4),F(36,4))),
        unknown=["rated_real_output","fabrication","measured_thermal_limit"],
        grid_count=len(rows),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(cases,sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
