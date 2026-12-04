"""Integer teaching arrays and virtual receipts; no actual media or hardware."""
import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction
from hashlib import sha256
from itertools import product


NAMES = """
missing-output duplicate-output wrong-generation wrong-input unexpected-output
wrong-range wrong-geometry wrong-interpretation short-plane swapped-chroma
y-max y-mean roi-max wrong-pts wrong-duration missing-adoption late-adoption
adoption-before-ready alias-storage unauthorized-fallback source-unproven
cleanup-unproven budget-short exact-control-drift reference-mismatch
""".split()
REASONS = {name:231+i for i,name in enumerate(NAMES)}
LABELS = ("F0","F1","F2")
COLOUR = ("matrix-q","transfer-q","primaries-q","left")
GEOMETRY = (4,4,"full-crop","8-bit")
ROI = (0,1,4,5)
COSTS = (2,5,2,3)


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


def original(i):
    return (tuple(40+3*i+j for j in range(16)), tuple(80+i+j for j in range(4)),
            tuple(144+i+j for j in range(4)))


def altered(dataset, changes):
    y,u,v = dataset
    out = list(y)
    for i,delta in changes:
        out[i] += delta
    return tuple(out),u,v


def padded(values, columns, stride, filler):
    return bytes(x for i in range(0,len(values),columns)
                 for x in (*values[i:i+columns],*([filler]*(stride-columns))))


def pack(dataset, layout):
    y,u,v = dataset
    if layout=="NV12":
        uv = tuple(x for pair in zip(u,v) for x in pair)
        return ((padded(y,4,6,239),padded(uv,4,6,240)),(6,6))
    return ((padded(y,4,5,247),padded(u,2,3,248),padded(v,2,3,249)),(5,3,3))


def active(plane, w, h, stride):
    need(stride>=w and len(plane)>=stride*(h-1)+w,"short-plane")
    return tuple(x for r in range(h) for x in plane[r*stride:r*stride+w])


@dataclass(frozen=True)
class Receipt:
    key: tuple
    storage: tuple
    at: Fraction


@dataclass(frozen=True)
class Observation:
    frame: str
    key: tuple
    storage: tuple
    layout: str
    planes: tuple
    strides: tuple
    pts: int
    duration: int
    rate: int
    origin: Fraction
    ready: Fraction
    adopt: Receipt | None
    geometry: tuple = GEOMETRY
    colour_range: str = "limited"
    interpretation: tuple = COLOUR


def key_for(i):
    return ("cell-q",7,LABELS[i],f"ink-{i}",2)


def make(i, software):
    start = Fraction(i,30)
    pts,mult = (3000*i,90000) if software else (2*i,60)
    inherit = altered(original(i),((0,1),(15,2))) if software and i==1 else original(i)
    layout = "I420" if software else "NV12"
    planes,strides = pack(inherit,layout)
    k = key_for(i)
    obj = ("software" if software else "hardware",7,f"storage-{i}",1)
    ready = start+Fraction(1,120)
    delay = Fraction(1,40) if software and i==2 else Fraction(1,60)
    return Observation(LABELS[i],k,obj,layout,planes,strides,pts,mult//30,mult,
                       Fraction(0),ready,Receipt(k,obj,start+delay))


def norm(frame):
    need(frame.geometry==GEOMETRY,"wrong-geometry")
    need(frame.colour_range=="limited","wrong-range")
    need(frame.interpretation==COLOUR,"wrong-interpretation")
    spec = {"NV12":((4,4),(4,2)), "I420":((4,4),(2,2),(2,2))}
    need(frame.layout in spec,"wrong-interpretation")
    dims = spec[frame.layout]
    need(len(frame.planes)==len(frame.strides)==len(dims),"short-plane")
    flat = [active(p,w,h,s) for p,s,(w,h) in zip(frame.planes,frame.strides,dims)]
    if frame.layout=="NV12":
        return flat[0],flat[1][::2],flat[1][1::2]
    return tuple(flat)


def digest(dataset):
    return sha256(bytes(x for channel in dataset for x in channel)).hexdigest()


def metrics(ref,candidate,exact):
    dy,du,dv = ([abs(a-b) for a,b in zip(r,c)] for r,c in zip(ref,candidate))
    cs = max(du+dv)
    ymax = max(dy)
    ymean = Fraction(sum(dy),16)
    rmax = max(dy[j] for j in ROI)
    need(cs==0,"swapped-chroma")
    need(not exact or ymax==0,"exact-control-drift")
    need(ymax<=2,"y-max")
    need(ymean<=Fraction(1,4),"y-mean")
    need(rmax<=1,"roi-max")
    return {"class":"exact" if ymax==0 else "bounded","y_max":ymax,
            "y_mean":str(ymean),"roi_max":rmax,"c_max":cs}


def window(pts,duration,rate,origin):
    need(rate>0,"wrong-pts")
    need(duration>0,"wrong-duration")
    return origin+Fraction(pts,rate),origin+Fraction(pts+duration,rate)


def timeline(f,index):
    start,end = window(f.pts,f.duration,f.rate,f.origin)
    anchor = Fraction(index,30)
    need(start==anchor,"wrong-pts")
    need(end==anchor+Fraction(1,30),"wrong-duration")
    need(f.adopt is not None and (f.adopt.key,f.adopt.storage)==(f.key,f.storage),
         "missing-adoption")
    need(f.adopt.at>=f.ready,"adoption-before-ready")
    deadline = anchor+Fraction(1,40)
    need(f.adopt.at<=deadline,"late-adoption")
    return start,end,deadline


def index_outputs(frames):
    result = {}
    for f in frames:
        need(f.frame in LABELS,"unexpected-output")
        need(f.frame not in result,"duplicate-output")
        ideal = key_for(LABELS.index(f.frame))
        need(f.key[0:2]==ideal[0:2],"wrong-generation")
        need(f.key==ideal,"wrong-input")
        result[f.frame] = f
    need(set(result)==set(LABELS),"missing-output")
    return result


def compare(hardware,software):
    h,s = index_outputs(hardware),index_outputs(software)
    records = []
    for i,label in enumerate(LABELS):
        a,b = h[label],s[label]
        need(a.storage[:3]!=b.storage[:3],"alias-storage")
        aw = timeline(a,i)
        bw = timeline(b,i)
        x,y = norm(a),norm(b)
        # Use authored data as the course oracle; the HW fixture is not assumed ideal.
        need(x==original(i),"reference-mismatch")
        ext = metrics(x,y,i!=1)
        records.append({"frame":label,"raw_sizes":[sum(map(len,a.planes)),sum(map(len,b.planes))],
                        "active_count":sum(map(len,x)),"canonical":[digest(x),digest(y)],
                        "metrics":ext,"presentation":[str(t) for t in aw[:2]],
                        "sw_adopted":str(b.adopt.at),"at_deadline":b.adopt.at==bw[2]})
    return records


@dataclass(frozen=True)
class Plan:
    permit: bool=True
    source: bool=True
    fresh: bool=True
    verified: bool=True
    cleanup: bool=True
    remaining: int=12


def fallback(p):
    need(p.permit,"unauthorized-fallback")
    need(p.source,"source-unproven")
    need(p.fresh,"alias-storage")
    need(p.verified,"missing-adoption")
    need(p.cleanup,"cleanup-unproven")
    need(p.remaining>=sum(COSTS),"budget-short")
    return "software"


def sweep():
    nt = ne = nf = 0
    for (a,b), r, s, d in product(product(range(-3,7),range(-3,7)),
                                     (30,60,90,120,90000),(60,90000),(-1,0,1)):
        begin,_ = window(a,1,r,Fraction(d))
        other,_ = window(b,1,s,Fraction(0))
        signed = (a+d*r)*s-b*r
        need((begin>other)-(begin<other)==(signed>0)-(signed<0),"timestamp sweep")
        nt += 1
    for errors in product(range(-3,4),repeat=4):
        x = original(0)
        y = altered(x,zip((0,1,6,15),errors))
        hist = [errors.count(e)+errors.count(-e) if e else errors.count(0) for e in range(4)]
        expected = hist[3]==0 and hist[1]+2*hist[2]+3*hist[3]<=4 and all(-1<=e<=1 for e in errors[:2])
        try:
            metrics(x,y,False)
        except Refused:
            got=False
        else:
            got=True
        need(got==expected,"pattern sweep")
        ne += 1
    for gates in product((False,True), repeat=5):
        outcomes = []
        for budget in (11,12,13):
            try:
                fallback(Plan(*gates,budget))
            except Refused:
                outcomes.append(False)
            else:
                outcomes.append(True)
        need(outcomes==([False,False,False] if False in gates else [False,True,True]),"fallback sweep")
        nf += 1
    return {"timestamp_cases":nt,"error_patterns":ne,"fallback_masks":nf}


def fixtures():
    return [make(i,False) for i in (2,0,1)],[make(i,True) for i in (1,2,0)]


def evidence():
    hardware,software=fixtures()
    records=compare(hardware,software)
    route=fallback(Plan(verified=len(records)==len(LABELS)))
    try:
        short=fallback(Plan(remaining=11))=="software"
    except Refused as exc:
        need(str(exc)=="budget-short",str(exc))
        short=False
    return {"inventory":{"planned":len(LABELS),"paired":len(records),"timely_adopted":len(records),
                         "hardware_arrival":[f.frame for f in hardware],
                         "software_arrival":[f.frame for f in software]},
            "records":records,
            "fallback":{"cost":sum(COSTS),"exact":route=="software","short":short,"route":route,
                        "storage_distinct":all(x.storage[:3]!=y.storage[:3]
                                               for x in hardware for y in software if x.frame==y.frame),
                        "published":"eligible-not-deployment"},"grids":sweep()}


def counterexample(name):
    h,s=fixtures()
    i=1
    b=s[0]
    if name=="missing-output":
        s.pop()
    elif name=="duplicate-output":
        s.append(b)
    elif name=="unexpected-output":
        s.append(replace(b,frame="F3"))
    elif name=="wrong-generation":
        s[0]=replace(b,key=("cell-q",6,*b.key[2:]))
    elif name=="wrong-input":
        s[0]=replace(b,key=(*b.key[:-1],1))
    elif name=="short-plane":
        s[0]=replace(b,planes=(b.planes[0][:18],*b.planes[1:]))
    elif name in ("swapped-chroma","y-max","y-mean","roi-max","exact-control-drift"):
        src=original(i)
        if name=="exact-control-drift":
            b=s[-1]
            src=altered(original(0),((15,1),))
        elif name=="swapped-chroma":
            y,u,v=src
            src=(y,v,u)
        else:
            changes={"y-max":((15,3),),"y-mean":tuple((j,1) for j in (6,7,8,9,10)),
                     "roi-max":((0,2),)}
            src=altered(src,changes[name])
        planes,strides=pack(src,b.layout)
        s[-1 if name=="exact-control-drift" else 0]=replace(b,planes=planes,strides=strides)
    elif name=="reference-mismatch":
        bad=altered(original(0),((15,1),))
        for stream,index in ((h,1),(s,2)):
            target = stream[index]
            planes,strides = pack(bad,target.layout)
            stream[index] = replace(target,planes=planes,strides=strides)
    elif name=="alias-storage":
        s[0]=replace(b,storage=make(1,False).storage)
    elif name in ("unauthorized-fallback","source-unproven","cleanup-unproven","budget-short"):
        kwargs={"unauthorized-fallback":{"permit":False},"source-unproven":{"source":False},
                "cleanup-unproven":{"cleanup":False},"budget-short":{"remaining":11}}
        fallback(replace(Plan(),**kwargs[name]))
        return
    else:
        changes={"wrong-range":{"colour_range":"full"},"wrong-geometry":{"geometry":(4,4,"crop-shift","8-bit")},
                 "wrong-interpretation":{"interpretation":(*COLOUR[:-1],"center")},
                 "wrong-pts":{"pts":3001},"wrong-duration":{"duration":2999},
                 "missing-adoption":{"adopt":None},
                 "late-adoption":{"adopt":replace(b.adopt,at=Fraction(7,120)+Fraction(1,90000))},
                 "adoption-before-ready":{"adopt":replace(b.adopt,at=Fraction(1,30))}}
        s[0]=replace(b,**changes[name])
    compare(h,s)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence",action="store_true")
    mode.add_argument("--reject",choices=NAMES)
    args=parser.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        counterexample(args.reject)
    except Refused as exc:
        if str(exc)==args.reject:
            print("REJECT",str(exc))
            return REASONS[str(exc)]
        print("UNVERIFIED",str(exc))
        return 70
    print("UNEXPECTED_ACCEPT",args.reject)
    return 70


if __name__=="__main__":
    raise SystemExit(main())
