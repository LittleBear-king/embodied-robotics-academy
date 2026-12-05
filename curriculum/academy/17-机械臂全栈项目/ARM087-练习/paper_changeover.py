from dataclasses import dataclass

Pt=tuple[int,int]
TRIAD=((0,0),(1,0),(0,1))

@dataclass(frozen=True)
class Pose:
    origin: Pt
    turn: int

@dataclass(frozen=True)
class Kit:
    robot: str
    tool: str
    tray: str
    epoch: int

@dataclass(frozen=True)
class Bundle:
    release: str
    robot: str
    tool: str
    tray: str
    zero_id: str
    tool_id: str
    tray_id: str
    zero: int
    sign: int
    flange: Pt
    local_tool: Pose
    base_tray: Pose
    unit: str = 'paper_grid'

@dataclass(frozen=True)
class Witness:
    binding: tuple[str,...]
    kit: Kit
    raw: int
    points: tuple[Pt,...]
    independently_checked: bool

def binding(b):
    return (b.release,b.robot,b.tool,b.tray,b.zero_id,b.tool_id,b.tray_id,b.unit)

def rotate(v,n):
    x,y=v
    return ((x,y),(-y,x),(-x,-y),(y,-x))[n%4]

def add(a,b):
    return a[0]+b[0],a[1]+b[1]

def sub(a,b):
    return a[0]-b[0],a[1]-b[1]

def predict(b,raw,points=TRIAD):
    angle=b.sign*(raw-b.zero)
    return tuple(rotate(sub(add(b.flange, rotate(add(b.local_tool.origin,
                    rotate(p,b.local_tool.turn)),angle)),b.base_tray.origin),-b.base_tray.turn)
                 for p in points)

def point(p):
    return isinstance(p,tuple) and len(p)==2 and all(type(x) is int for x in p)

def quarter(n):
    return type(n) is int and 0<=n<4

def audit(candidate,approved,installed,witness,tol=0):
    # Pure paper acceptance, not a motion authorization.
    if (type(tol) is not int or tol<0 or candidate.unit!='paper_grid'
        or not quarter(candidate.zero) or not quarter(candidate.local_tool.turn)
        or not quarter(candidate.base_tray.turn)
        or type(candidate.sign) is not int or candidate.sign not in (-1,1)
        or not all(point(p) for p in (candidate.flange,candidate.local_tool.origin,candidate.base_tray.origin))
        or any(not isinstance(s,str) or not s.strip() for s in binding(candidate))):
        return 'invalid_bundle',None
    if candidate!=approved:
        return 'unapproved_bundle',None
    if ((installed.robot,installed.tool,installed.tray)!=(candidate.robot,candidate.tool,candidate.tray)
        or type(installed.epoch) is not int or installed.epoch<0):
        return 'different_kit',None
    if witness is None:
        return 'witness_missing',None
    if (witness.independently_checked is not True or witness.binding!=binding(candidate)
            or witness.kit!=installed or not quarter(witness.raw)
            or len(witness.points)!=len(TRIAD) or not all(point(p) for p in witness.points)):
        return 'witness_unproved',None
    errors=tuple(sub(a,b) for a,b in zip(predict(candidate,witness.raw),witness.points))
    residual=max(abs(v) for e in errors for v in e)
    return ('paper_match' if residual<=tol else 'residual_reject'),errors
