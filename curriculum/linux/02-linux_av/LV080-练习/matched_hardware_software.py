"""Pure paired-route teaching fixture. No devices, timestamps or media are read."""
import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction
from hashlib import sha256
from itertools import product


NAMES = """
missing-plan duplicate-plan wrong-input wrong-generation wrong-role readiness-not-adoption
late-adoption wrong-target nonlinear-layout wrong-spec alias-object stale-completion
missing-route-proof wrong-route-object wrong-direction premature-retire coexist-budget
domain-budget time-budget not-approved wrong-therm-cohort hardware-build-only
source-unproven both-reference-wrong one-order-is-not-balanced
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
N=6
SCOPE=("pair-q",7)
PROFILE=(4,4,"limited","fixed-matrix","full-crop","8-bit")
ROLE="preview"
CAPS=("build","access","runtime","offer","configured")
COSTS=(2,4,2,3)


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


def pixels(i):
    return (tuple(32+2*i+j for j in range(16)),tuple(80+i+j for j in range(4)),
            tuple(140+i+j for j in range(4)))


def hash_active(vals):
    return sha256(bytes(x for p in vals for x in p)).hexdigest()


def source_for(i):
    return (*SCOPE,f"F{i}",2,hash_active(pixels(i)))


def pack(vals,kind):
    y,c,d=vals
    if kind=="NV12":
        return y,tuple(v for cd in zip(c,d) for v in cd)
    return y,c,d


def normalize(obs):
    need(obs.layout in ("NV12","I420"),"nonlinear-layout")
    need(obs.profile==PROFILE,"wrong-spec")
    lengths=tuple(map(len,obs.data))
    need(lengths==((16,8) if obs.layout=="NV12" else (16,4,4)),"wrong-spec")
    if obs.layout=="NV12":
        y,uv=obs.data
        return y,uv[::2],uv[1::2]
    return obs.data


def phase(t):
    matches=[name for name,a,b in (("cold",0,30),("hot",30,60)) if a<=t<b]
    need(len(matches)==1,"wrong-therm-cohort")
    return matches[0]


@dataclass(frozen=True)
class Stamp:
    source: tuple
    object: tuple
    tick: int


@dataclass(frozen=True)
class Route:
    source: tuple
    object: tuple
    actor: str
    operation: str
    domain: str


@dataclass(frozen=True)
class Obs:
    path: str
    frame: int
    source: tuple
    cohort: str
    role: str
    cap_status: tuple
    layout: str
    profile: tuple
    storage: tuple | None
    data: tuple
    ready: Stamp | None
    route: Route | None
    adopted: Stamp | None
    block: tuple | None = None


HARD=(4,5,5,10,None,10)
SOFT=(7,7,8,7,7,7)


def observation(i,path):
    identity=source_for(i)
    hardware=path=="hardware"
    layout="NV12" if hardware else "I420"
    delay=(HARD if hardware else SOFT)[i]
    cohort=phase(10*i)
    if delay is None:
        # Confirmed completely held typed pool; no output claimed.
        return Obs(path,i,identity,cohort,ROLE,CAPS,layout,PROFILE,None,(),None,None,None,
                   ("T",2,2,identity))
    storage=("hpool" if hardware else "spool",7,i%2,i//2+1)
    ready=Stamp(identity,storage,10*i+delay-1)
    adopt=Stamp(identity,storage,10*i+delay)
    return Obs(path,i,identity,cohort,ROLE,CAPS,layout,PROFILE,storage,pack(pixels(i),layout),
               ready,Route(identity,storage,"consumer","read","P" if hardware else "Q"),adopt)


def admit(obs,path):
    need(obs.path==path and obs.role==ROLE,"wrong-role")
    need(obs.source[:2]==SCOPE,"wrong-generation")
    need(obs.source==source_for(obs.frame),"wrong-input")
    need(obs.cohort==phase(10*obs.frame),"wrong-therm-cohort")
    need(obs.cap_status==CAPS,"hardware-build-only")
    need(obs.profile==PROFILE,"wrong-spec")


def assess(obs,path):
    admit(obs,path)
    base=10*obs.frame
    if obs.block is not None:
        need(obs.block==("T",2,2,obs.source) and
             all(x is None for x in (obs.storage,obs.route,obs.ready,obs.adopted))
             and not obs.data,"wrong-spec")
        return ("blocked-pool",None,None)
    need(obs.storage is not None and obs.storage[1]==SCOPE[1],"wrong-generation")
    vals=normalize(obs)
    need(vals==pixels(obs.frame),"both-reference-wrong")
    need(obs.ready is not None and (obs.ready.source,obs.ready.object)==(obs.source,obs.storage)
         and obs.ready.tick>=base,"stale-completion")
    need(obs.route is not None,"missing-route-proof")
    need((obs.route.source,obs.route.object)==(obs.source,obs.storage),"wrong-route-object")
    need((obs.route.actor,obs.route.operation)==("consumer","read"),"wrong-direction")
    need(obs.route.domain==("P" if path=="hardware" else "Q"),"wrong-route-object")
    h=hash_active(vals)
    if obs.adopted is None:
        return ("unknown",None,h)
    need((obs.adopted.source,obs.adopted.object)==(obs.source,obs.storage)
         and obs.adopted.tick>=obs.ready.tick,"wrong-target")
    return ("on-time" if obs.adopted.tick-base<=8 else "late",obs.adopted.tick,h)


def indexed(seq,path):
    out={}
    for o in seq:
        need(o.frame not in out,"duplicate-plan")
        need(0<=o.frame<N,"missing-plan")
        out[o.frame]=(o,assess(o,path))
    need(set(out)==set(range(N)),"missing-plan")
    return out


def summarize(book):
    rows=[]
    phases={}
    for i,(_,entry) in sorted(book.items()):
        status,adopted,hash_id=entry
        rows.append([f"F{i}",10*i,adopted,status,hash_id])
    for p in ("cold","hot"):
        members=[(i,entry) for i,(_,entry) in sorted(book.items()) if phase(10*i)==p]
        states=[entry[0] for _,entry in members]
        durations=sorted(entry[1]-10*i for i,entry in members if entry[1] is not None)
        k=(95*len(durations)+99)//100
        phases[p]={"offered":len(members),"timely":states.count("on-time"),
                   "late":states.count("late"),"blocked":states.count("blocked-pool"),
                   "unknown":states.count("unknown"),"p95_completed":durations[k-1] if k else None}
    return {"frames":rows,"phases":phases}


def pair(hard,soft):
    hb=indexed(hard,"hardware")
    sb=indexed(soft,"software")
    gaps=[]
    pairs=0
    unpaired=[]
    compatible=0
    for i in range(N):
        h,a=hb[i]
        s,b=sb[i]
        need(h.source==s.source,"wrong-input")
        compatible+=1
        if h.storage is not None and s.storage is not None:
            need(h.storage[:3]!=s.storage[:3],"alias-object")
        if a[1] is not None and b[1] is not None:
            need(a[2]==b[2],"both-reference-wrong")
            pairs+=1
            gaps.append(b[1]-a[1])
        else:
            gaps.append(None)
            if b[2] is not None and a[2] is None:
                unpaired.append(f"F{i}")
    canonical={"roster":[f"F{i}" for i in range(N)],"compatible_source":compatible,
               "exact_canonical_pairs":pairs,"paired_delays":gaps,"matched_extant_pairs":pairs,
               "reference_required_for_sw_only":unpaired,
               "arrivals_not_pairing":[x.frame for x in hard]!=[x.frame for x in soft]}
    return summarize(hb),summarize(sb),canonical


OLD_STORE=("hpool",7,0,3)
DIRECT={"P":(24,48)}  # writes, reads
COPY={"P":(24,48),"Q":(24,24)}


def modeled(ops):
    return {domain:sum(pair) for domain,pair in ops.items()}


@dataclass(frozen=True)
class Switch:
    approved: bool=True
    source_verified: bool=True
    old_returned: bool=True
    coexist_approved: bool=False
    cap_bytes: int=119
    domain_cap: tuple=(72,48)
    remaining: int=11
    preflight_start: int=29


def cutover(probe,rule):
    need(rule.approved,"not-approved")
    need(rule.source_verified,"source-unproven")
    status,_,_=assess(probe,"software")
    need(status!="unknown","readiness-not-adoption")
    need(status=="on-time","late-adoption")
    need(probe.storage[:3]!=OLD_STORE[:3],"alias-object")
    need(rule.old_returned or rule.coexist_approved,"premature-retire")
    need((0 if rule.old_returned else 72)+48<=rule.cap_bytes,"coexist-budget")
    available=dict(zip(("P","Q"),rule.domain_cap))
    need(all(total<=available[d] for d,total in modeled(COPY).items()),"domain-budget")
    need(min(rule.remaining,10*probe.frame-rule.preflight_start)>=sum(COSTS),"time-budget")
    return True


def guarded(fn,reason):
    try:
        return fn()
    except Refused as exc:
        need(str(exc)==reason,str(exc))
        return False


def controlled_order(rows):
    need(set(rows)=={"AB","BA"},"one-order-is-not-balanced")
    h1,s2=rows["AB"]
    s1,h2=rows["BA"]
    diffs=[s2-h1,s1-h2]
    gap=Fraction(sum(diffs),len(diffs))
    return {"AB":rows["AB"],"BA":rows["BA"],"software_minus_hardware":diffs,
            "mean_gap":int(gap) if gap.denominator==1 else str(gap),"first_only_gap":diffs[0]}


def fixtures():
    return ([observation(i,"hardware") for i in (4,0,2,5,3,1)],
            [observation(i,"software") for i in (1,5,3,0,4,2)])


def sweeps():
    a=b=c=0
    for hard,soft,order in product(range(1,6),repeat=3):
        r=controlled_order({"AB":(hard,soft+order),"BA":(soft,hard+order)})
        need(r["mean_gap"]==soft-hard,"order sweep")
        a+=1
    for approved,source,fresh,clean,room,domain in product((False,True),repeat=6):
        f=observation(4,"software")
        if not fresh:
            f=replace(f,storage=OLD_STORE,ready=replace(f.ready,object=OLD_STORE),
                      adopted=replace(f.adopted,object=OLD_STORE),route=replace(f.route,object=OLD_STORE))
        try:
            cutover(f,Switch(approved,source,clean,False,119 if room else 47,
                             (72,48) if domain else (73,47)))
        except Refused:
            accepted=False
        else:
            accepted=True
        need(accepted==all((approved,source,fresh,clean,room,domain)),"fallback sweep")
        b+=1
    for i in range(60):
        need(phase(i)==("cold","hot")[i//30],"phase sweep")
        c+=1
    return {"order_cases":a,"fallback_masks":b,"phase_membership":c}


def proof(o):
    return {"layout":o.layout,"cap":o.cap_status,"ready":o.ready.tick,
            "adopted":o.adopted.tick,"scope":o.source[:3],"object":o.storage,
            "route":[o.route.actor,o.route.operation,o.route.domain]}


def evidence():
    h,s,paired=pair(*fixtures())
    f=observation(4,"software")
    unknown=replace(f,adopted=None)
    unk=assess(unknown,"software")[0]
    enter=Switch()
    old=replace(enter,old_returned=False,coexist_approved=True,cap_bytes=120)
    base_ok=cutover(f,enter)
    prefer=all(g>0 for g in paired["paired_delays"][:3]) and h["phases"]["cold"]["timely"]==3
    hot_ok=base_ok and s["phases"]["hot"]["timely"]==3 and h["phases"]["hot"]["timely"]<3
    return {"pair":paired,
            "policy":{"cold":"prefer-hardware" if prefer else "undecided",
                      "hot":"software-eligible-not-switched" if hot_ok else "undecided",
                      "physical-traffic":"unmeasured","thermal-attribution":"not-inferred"},
            "runs":{"hardware":h,"software":s},
            "proof":{"HW-F0":proof(observation(0,"hardware")),"SW-F4":proof(f),
                     "HW-F4-block":observation(4,"hardware").block[:3],
                     "preflight_window":[enter.preflight_start,10*f.frame]},
            "unknown_probe":{"frame":"F4","ready":unknown.ready.tick,"status":unk,
                             "not_equivalent_to_block":unk!=h["frames"][4][3]},
            "budget":{"time":sum(COSTS),"time_exact":base_ok,
                      "time_short":guarded(lambda:cutover(f,replace(enter,remaining=10)),"time-budget"),
                      "preflight_too_late":guarded(lambda:cutover(f,replace(enter,preflight_start=30)),
                                                     "time-budget"),
                      "old_bytes":72,"new_bytes":48,"coexist_required":120,
                      "coexist_120":cutover(f,old),
                      "coexist_119":guarded(lambda:cutover(f,replace(old,cap_bytes=119)),"coexist-budget"),
                      "after_return_119":base_ok,"direct_domain_bytes":modeled(DIRECT),"copy_domain_bytes":modeled(COPY),
                      "domain_equal_total_wrong_split":guarded(
                          lambda:cutover(f,replace(enter,domain_cap=(73,47))),"domain-budget")},
            "order":controlled_order({"AB":(5,10),"BA":(7,8)}),"grids":sweeps()}


def counterexample(name):
    h,s=fixtures()
    b=observation(4,"software")
    if name=="missing-plan":
        pair(h[:-1],s)
    elif name=="duplicate-plan":
        pair(h+[h[0]],s)
    elif name=="one-order-is-not-balanced":
        controlled_order({"AB":(5,10)})
    elif name=="both-reference-wrong":
        z=pixels(0)
        bad=((z[0][0]+1,*z[0][1:]),z[1],z[2])
        pair([replace(o,data=pack(bad,o.layout)) if o.frame==0 else o for o in h],
             [replace(o,data=pack(bad,o.layout)) if o.frame==0 else o for o in s])
    elif name in ("readiness-not-adoption","late-adoption","alias-object"):
        if name=="readiness-not-adoption":
            b=replace(b,adopted=None)
        elif name=="late-adoption":
            b=replace(b,adopted=replace(b.adopted,tick=49))
        else:
            b=replace(b,storage=OLD_STORE,ready=replace(b.ready,object=OLD_STORE),
                      adopted=replace(b.adopted,object=OLD_STORE),route=replace(b.route,object=OLD_STORE))
        cutover(b,Switch())
    elif name in ("wrong-input","wrong-generation","wrong-role","wrong-target","nonlinear-layout",
                  "wrong-spec","stale-completion","missing-route-proof","wrong-route-object",
                  "wrong-direction","wrong-therm-cohort","hardware-build-only"):
        alt={"wrong-input":{"source":(*b.source[:3],1,b.source[-1])},
             "wrong-generation":{"source":(SCOPE[0],6,*b.source[2:])},"wrong-role":{"role":"encode"},
             "wrong-target":{"adopted":replace(b.adopted,object=("spool",7,1,1))},
             "nonlinear-layout":{"layout":"opaque"},"wrong-spec":{"profile":(*PROFILE[:-1],"10-bit")},
             "stale-completion":{"ready":replace(b.ready,source=source_for(3))},
             "missing-route-proof":{"route":None},"wrong-route-object":{"route":replace(b.route,object=OLD_STORE)},
             "wrong-direction":{"route":replace(b.route,operation="write")},"wrong-therm-cohort":{"cohort":"cold"},
             "hardware-build-only":{"cap_status":("build",)}}
        if name=="hardware-build-only":
            a=h[1]
            assess(replace(a,**alt[name]),"hardware")
        else:
            assess(replace(b,**alt[name]),"software")
    else:
        alt={"premature-retire":{"old_returned":False},
             "coexist-budget":{"old_returned":False,"coexist_approved":True},
             "domain-budget":{"domain_cap":(73,47)},"time-budget":{"remaining":10},
             "not-approved":{"approved":False},"source-unproven":{"source_verified":False}}
        cutover(b,replace(Switch(),**alt[name]))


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
