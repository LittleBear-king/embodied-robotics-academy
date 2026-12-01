"""Synthetic steady thermal circuit and ideal bracket proxy, no ratings."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q


@dataclass(frozen=True)
class Case:
    name: str
    k_w_m_k: Q
    e_pa: Q
    t_m: Q = Q(".004")
    heat_area_m2: Q = Q(".0004")
    contact_k_w: Q = Q(".6")
    sink_k_w: Q = Q(".2")
    bypass_k_w: Q = Q("2.8")
    width_m: Q = Q(".020")
    length_m: Q = Q(".025")
    k_rot_nm_per_rad: Q | None = None


A=Case("A synthetic conductive-stiff",Q(150),Q(70_000_000_000))
B=Case("B synthetic less conductive-compliant",Q(4),Q(7_000_000_000))


def solve_heat(c, p=Q(15), ambient=Q(25)):
    p,ambient=Q(p),Q(ambient)
    if min(c.k_w_m_k,c.t_m,c.heat_area_m2,c.contact_k_w,c.sink_k_w,c.bypass_k_w)<=0 or p<0:
        raise ValueError("positive represented thermal parameters and nonnegative heat required")
    bulk=c.t_m/(c.k_w_m_k*c.heat_area_m2)
    main=bulk+c.contact_k_w+c.sink_k_w
    r=1/(1/main+1/c.bypass_k_w)
    rise=p*r
    q_main,q_bypass=rise/main,rise/c.bypass_k_w
    return {"bulk":bulk,"r":r,"rise":rise,"hot":ambient+rise,
            "after_bulk":ambient+rise-q_main*bulk,
            "after_contact":ambient+q_main*c.sink_k_w,
            "q_main":q_main,"q_bypass":q_bypass}


def solve_beam(c,f=Q(30), kt=Q("2.25")):
    f,kt=Q(f),Q(kt)
    if (min(c.t_m,c.width_m,c.length_m,c.e_pa)<=0 or kt<1
        or (c.k_rot_nm_per_rad is not None and c.k_rot_nm_per_rad<=0)):
        raise ValueError("outside the synthetic beam domain")
    i=c.width_m*c.t_m**3/12
    clamp=f*c.length_m**3/(3*c.e_pa*i)
    rotation=0 if c.k_rot_nm_per_rad is None else f*c.length_m**2/c.k_rot_nm_per_rad
    nominal=f*c.length_m*c.t_m/(2*i)
    return {"second_moment_m4":i,"rigid_m":clamp,"base_rotation_m":rotation,
            "deflection_m":clamp+rotation,"nominal_pa":nominal,"local_proxy_pa":kt*nominal}


if __name__=="__main__":
    for c in (A,B,replace(A,contact_k_w=Q("1.2")),replace(A,t_m=Q(".008")),
                 replace(A,k_rot_nm_per_rad=Q(1500))):
        print(c.name,c.t_m,c.contact_k_w,c.k_rot_nm_per_rad)
        print("heat", {k:float(v) for k,v in solve_heat(c).items()})
        print("beam", {k:float(v) for k,v in solve_beam(c).items()})
