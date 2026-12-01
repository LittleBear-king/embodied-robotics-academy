"""J099 independent witness replay; offline and never a fit/operation approval."""
import csv
import io
import math
import json
from pathlib import Path


def check(witness, observation):
    rows=list(csv.DictReader(io.StringIO(witness)))
    if len(rows)!=1:
        raise ValueError("expected one synthetic witness")
    r=rows[0]
    anchor=tuple(float(r[f"datum_{k}_mm"]) for k in "xyz")
    mark=tuple(float(r[f"mark_{k}_mm"]) for k in "xyz")
    radial,height=(float(r[k]) for k in ("radius_mm","height_mm"))
    line=tuple(b-a for a,b in zip(anchor,mark))
    norma=math.hypot(*line)
    p,u=observation["axis_point_mm"],observation["axis_unit"]
    if len(p)!=3 or len(u)!=3 or min(norma,radial,height)<=0 or not all(
            map(math.isfinite, (*line,*anchor,radial,height,*p,*u,observation["radius_mm"],observation["volume_mm3"]))):
        raise ValueError("invalid or degenerate paper geometry")
    target=tuple(x/norma for x in line)
    sign=sum(x*y for x,y in zip(target,u))
    ax_match=abs(math.hypot(*u)-1)<1e-9 and abs(abs(sign)-1)<1e-9
    offset=tuple(x-y for x,y in zip(p,anchor))
    along=sum(x*y for x,y in zip(offset,target))
    line_error=math.hypot(*(a-along*b for a,b in zip(offset,target)))
    vol=math.pi*radial**2*height
    checks={"line_shape":ax_match and line_error<1e-8,
            "radius":abs(observation["radius_mm"]-radial)<1e-8,
            "volume":abs(observation["volume_mm3"]-vol)<1e-7}
    return {"checks":checks,"paper_witness_matches":all(checks.values()),
            "axis_oriented_by_witness":tuple(x*(1 if sign>=0 else -1) for x in u) if ax_match else None,
            "expected_volume_mm3":vol,"actual_joint_or_fit_qualified":False}


if __name__=="__main__":
    import sys
    folder=Path(__file__).parent
    inp=Path(sys.argv[1]) if len(sys.argv)>1 else folder/"example_observation.json"
    print(json.dumps(check((folder/"witness.csv").read_text(),json.loads(inp.read_text())),ensure_ascii=False,sort_keys=True))
