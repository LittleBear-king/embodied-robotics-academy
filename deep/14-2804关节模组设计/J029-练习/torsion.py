"""Synthetic signed scan and ideal two-inertia local torsional mode."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import pi, sqrt


@dataclass(frozen=True)
class Branch:
    intercept_rad: Q
    stiffness_nm_per_rad: Q


def linear_fit(rows):
    pairs = [(Q(t), Q(q)) for t,q in rows]
    if len(pairs) < 2:
        raise ValueError("two distinct branch loads needed")
    x,y = zip(*pairs)
    n = len(pairs)
    meanx, meany = sum(x)/n,sum(y)/n
    sxx = sum((v-meanx)**2 for v in x)
    if sxx == 0:
        raise ValueError("constant torque cannot identify compliance")
    sxy = sum((a-meanx)*(b-meany) for a,b in pairs)
    compliance = sxy/sxx
    if compliance <= 0:
        raise ValueError("nonpositive compliance: check coordinate sign/scope")
    return Branch(meany-meanx*compliance,1/compliance)


def identify(rows):
    groups = {1:[], -1:[]}
    for t,q in rows:
        t = Q(t)
        if t:
            groups[1 if t > 0 else -1].append((t,q))
    neg,pos = linear_fit(groups[-1]),linear_fit(groups[1])
    gap = pos.intercept_rad-neg.intercept_rad
    if gap < 0:
        raise ValueError("branch order inconsistent with simple unpreloaded gap")
    return {"negative":neg,"positive":pos,"gap_rad":gap,
            "datum_rad":(pos.intercept_rad+neg.intercept_rad)/2}


def torque(q,minus,plus,kn,kp):
    q,minus,plus,kn,kp = map(Q,(q,minus,plus,kn,kp))
    if minus > plus or min(kn,kp) <= 0:
        raise ValueError("bad toy law")
    return kn*(q-minus) if q<minus else kp*(q-plus) if q>plus else Q(0)


def normalized_mode(k, jm_motor, ratio, jl_output):
    k,jm_motor,ratio,jl_output = map(Q,(k,jm_motor,ratio,jl_output))
    if min(k,jm_motor,ratio,jl_output) <= 0:
        raise ValueError("positive engaged stiffness, inertias and ratio required")
    jm_output = jm_motor * ratio ** 2
    squared = k*(1/jm_output + 1/jl_output)
    return jm_output, squared, sqrt(squared)/(2*pi)


SCAN = tuple((Q(v), Q(d)+Q(v,k)) for values,d,k in (
    ((-3,-2,-1),"-.003",60),
    ((1,2,3),".009",80),
) for v in values)
SCAN += ((Q(0),Q(".003")),)


if __name__ == "__main__":
    out = identify(SCAN)
    print(out)
    for key in ("negative","positive"):
        print(key,"reflected inertia, omega^2, frequency Hz",
              normalized_mode(out[key].stiffness_nm_per_rad,".002",4,".040"))
