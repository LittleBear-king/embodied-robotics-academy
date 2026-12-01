"""Invented ball-bearing catalog and static/dynamic scope demo, no selection."""
from dataclasses import dataclass
from fractions import Fraction as Q


@dataclass(frozen=True)
class Catalog:
    label: str = "fictional-J032-ball"
    C_n: Q = Q(3000)
    C0_n: Q = Q(1000)
    threshold: Q = Q(".30")
    x: Q = Q(".56")
    y: Q = Q("1.5")
    x0: Q = Q(".60")
    y0: Q = Q(".50")
    teaching_static_screen: Q = Q("1.20")


@dataclass(frozen=True)
class Stage:
    name: str
    mode: str
    minutes: Q
    rpm: Q
    radial_n: Q
    axial_n: Q


FIXTURE = (
    Stage("cruise","revolving",10,120,300,45),
    Stage("return","revolving",10,-60,450,225),
    Stage("hold","hold",5,0,900,750),
)


def dynamic_load(fr,fa,cat):
    if fr <= 0 or fa < 0:
        raise ValueError("fictional dynamic factors require positive radial and nonnegative axial magnitudes")
    return fr if fa <= cat.threshold*fr else cat.x*fr+cat.y*fa


def static_load(fr,fa,cat):
    if min(fr,fa)<0:
        raise ValueError("static inputs are load magnitudes")
    return max(fr,cat.x0*fr+cat.y0*fa)


def audit(stages,cat=Catalog()):
    if not stages or min(cat.C_n,cat.C0_n,cat.teaching_static_screen)<=0:
        raise ValueError("empty load history or invalid invented catalog")
    static_rows=[]
    rotating=[]
    outside=[]
    duration=Q(0)
    for row in stages:
        minute,rpm,fr,fa=map(Q,(row.minutes,row.rpm,row.radial_n,row.axial_n))
        if minute<=0 or (row.mode=="hold" and rpm) or (row.mode=="revolving" and rpm==0):
            raise ValueError("inconsistent duration, speed or mode")
        duration+=minute
        static_rows.append((row.name,static_load(fr,fa,cat)))
        if row.mode=="revolving":
            rotating.append((row.name,abs(rpm)*minute,dynamic_load(fr,fa,cat)))
        elif row.mode!="hold":
            outside.append(row.name)
    static_name,static_peak=max(static_rows,key=lambda pair:pair[1])
    s0=cat.C0_n/static_peak if static_peak else None
    result={"static_name":static_name,"static_peak_n":static_peak,"s0":s0,
            "clears_teaching_static_screen":s0 is not None and s0>=cat.teaching_static_screen,
            "rotating_rows":rotating,"total_minutes":duration}
    if outside:
        return result | {"dynamic_status":"outside_simple_revolving_scope","outside":outside}
    num=sum(n for _,n,p in rotating)
    if not num:
        return result | {"dynamic_status":"no_revolution_based_life"}
    cube=sum(n*p**3 for _,n,p in rotating)/num
    life=Q(10**6)*cat.C_n**3/cube
    mean_rpm=num/duration
    return result | {"dynamic_status":"synthetic_basic_rating_life","N_cycle":num,
                     "P_eq_cube":cube,"P_eq_n":float(cube)**(1/3),
                     "L10_revolutions":life,"effective_rpm":mean_rpm,
                     "L10_hours_for_repeated_schedule":life/(60*mean_rpm)}


if __name__ == "__main__":
    r=audit(FIXTURE)
    for k,v in r.items():
        print(k,float(v) if isinstance(v,Q) else v)
