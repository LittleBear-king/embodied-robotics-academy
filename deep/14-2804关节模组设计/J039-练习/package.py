"""Synthetic paper-only traceability and service-envelope audit."""
from dataclasses import dataclass
from fractions import Fraction as Q


REQUIRED = {"drawing", "cad", "process", "service"}


@dataclass(frozen=True)
class Artifact:
    role: str
    revision: str
    geometry_ref: str
    datum_ref: str
    evidence_kind: str


RECORDS=(
    Artifact("drawing","DR-F","housing-demo-R3","base-A2","paper specification"),
    Artifact("cad","CAD-C","housing-demo-R3","base-A2","synthetic geometry"),
    Artifact("process","PR-B","housing-demo-R3","base-A2","plan only"),
    Artifact("service","SV-A","housing-demo-R3","base-A2","synthetic envelope"),
)


def verify_manifest(records):
    records=list(records)
    if {r.role for r in records} != REQUIRED or len(records)!=len(REQUIRED):
        return "missing_or_duplicate_artifact"
    if (len({r.geometry_ref for r in records})!=1 or len({r.datum_ref for r in records})!=1
        or not all(r.revision and r.geometry_ref and r.datum_ref and r.evidence_kind for r in records)):
        return "mixed_or_unstated_geometry_or_datum"
    return "references_align_only"


def qv(v):
    if len(v)!=3:
        raise ValueError("three-axis geometry required")
    return tuple(map(Q,v))


@dataclass(frozen=True)
class Obstacle:
    name: str
    lo: tuple
    hi: tuple
    state: str = "present"


BOXES=(
    Obstacle("cross-path panel",(5,"-.4",-1),("5.6",".4",1)),
    Obstacle("permanent off-axis zone",(2,2,-1),(8,4,1)),
)
START,END,HALF = (0,0,0),(10,0,0),(".8",".5",".5")


def overlaps_along_segment(a,b,lo,hi,half):
    """Closed box collision under one translating, unrotated envelope."""
    a,b,lo,hi,half=map(qv,(a,b,lo,hi,half))
    if any(u>v or h<0 for u,v,h in zip(lo,hi,half)):
        raise ValueError("invalid represented boundaries")
    enter,leave=Q(0),Q(1)
    for x,y,l,u,h in zip(a,b,lo,hi,half):
        lower,upper=l-h,u+h
        shift=y-x
        if not shift:
            if not lower<=x<=upper:
                return None
            continue
        c,d=(lower-x)/shift,(upper-x)/shift
        enter=max(enter,min(c,d))
        leave=min(leave,max(c,d))
        if enter>leave:
            return None
    return enter,leave


def review(a,b,half,obstacles,assumed_removed=frozenset()):
    obstacles=list(obstacles)
    if not obstacles or len({x.name for x in obstacles})!=len(obstacles):
        raise ValueError("represented obstacle list empty or ambiguous")
    unknown=[]
    blocks=[]
    for record in obstacles:
        if record.state=="unknown":
            unknown.append(record.name)
        elif record.state=="removed":
            if record.name not in assumed_removed:
                unknown.append(record.name)
        elif record.state=="present":
            hit=overlaps_along_segment(a,b,record.lo,record.hi,half)
            if hit is not None:
                blocks.append((record.name,hit))
        else:
            raise ValueError("unsupported obstacle identity")
    return {"window":"blocked_witness" if blocks else
                       "insufficient_scene" if unknown else "clear_in_represented_sweep_only",
            "blockers":blocks,"unknown":unknown}


if __name__=="__main__":
    from dataclasses import replace
    print("COURSE SYNTHETIC ONLY | drawing, cad, process plan, service envelope:",verify_manifest(RECORDS))
    print("endpoint",review(END,END,HALF,BOXES))
    print("whole sweep",review(START,END,HALF,BOXES))
    variant=(replace(BOXES[0],state="removed"),BOXES[1])
    print("state missing evidence",review(START,END,HALF,variant))
    print("explicit paper-only candidate state",review(START,END,HALF,variant,{"cross-path panel"}))
