"""Synthetic exchange of printed cards; no reset, storage, or fault injection."""
from itertools import product

PHASES = ("proposal","shade","line","review","seal","receipt")
OLD = ("old","gray","thin")
NEW = ("new","green","wide")
NORMAL = tuple(("this",p) for p in PHASES)

def summarize(events, old_present):
    next_phase = 0
    rejected = []
    for i,(identity,phase) in enumerate(events):
        if identity=="this" and next_phase<len(PHASES) and phase==PHASES[next_phase]:
            next_phase+=1
        else:
            rejected.append(i)
    present = NEW if next_phase>=5 else OLD if old_present else None
    return present, ("seen" if next_phase==6 else "missing"), tuple(rejected), PHASES[next_phase:]

def independent(events, old_present):
    accepted = {}
    boundary = -1
    for phase in PHASES:
        positions = [i for i,event in enumerate(events) if i>boundary and event==("this",phase)]
        if not positions:
            break
        boundary = min(positions)
        accepted[phase] = boundary
    predicted = NEW if "seal" in accepted else OLD if old_present else None
    receipt = "seen" if "receipt" in accepted else "missing"
    leftovers = tuple(i for i in range(len(events)) if i not in accepted.values())
    return predicted,receipt,leftovers,tuple(p for p in PHASES if p not in accepted)

def need(ok,where):
    if not ok:
        raise RuntimeError(where)

def main():
    cuts=(
        (OLD,"missing",(),PHASES),
        (OLD,"missing",(),PHASES[1:]),
        (OLD,"missing",(),PHASES[2:]),
        (OLD,"missing",(),PHASES[3:]),
        (OLD,"missing",(),PHASES[4:]),
        (NEW,"missing",(),PHASES[5:]),
        (NEW,"seen",(),()),
    )
    for cut,answer in enumerate(cuts):
        pre=NORMAL[:cut]
        need(summarize(pre,True)==independent(pre,True)==answer,("cut",cut))
    cuts2=(
        ((("this","seal"),)+NORMAL[:4],True,(OLD,"missing",(0,),PHASES[4:])),
        (NORMAL[:4]+(("other","seal"),),True,(OLD,"missing",(4,),PHASES[4:])),
        (NORMAL[:5]+(("other","receipt"),),False,(NEW,"missing",(5,),PHASES[5:])),
        (NORMAL[:4],False,(None,"missing",(),PHASES[4:])),
        (NORMAL[:4]+(("this","receipt"),)+NORMAL[4:],True,(NEW,"seen",(4,),())),
    )
    for trace,old,answer in cuts2:
        need(summarize(trace,old)==independent(trace,old)==answer,("anchor",trace))
    grid=0
    menu=NORMAL+(("other","seal"),("other","receipt"))
    for size in range(6):
        for trace in product(menu,repeat=size):
            for oldest in (False,True):
                actual=summarize(trace,oldest)
                need(actual==independent(trace,oldest),("grid",trace,oldest))
                need(actual[0] in (OLD,NEW,None) and (actual[0] is not None or not oldest),("whole",actual))
                need(actual[1]=="missing" or actual[0]==NEW,("receipt",actual))
                grid+=1
    tagged=0
    for identities in product(("this","other","lost"),repeat=6):
        trace=tuple((identity,phase) for identity,phase in zip(identities,PHASES) if identity!="lost")
        for old in (False,True):
            need(summarize(trace,old)==independent(trace,old),("tags",identities,old))
            tagged+=1
    print(f"explicit={len(cuts)+len(cuts2)} grid={grid} tagged={tagged} device=not-run")
    print("cuts:",tuple((c[0][0],c[1]) for c in cuts))
if __name__ == "__main__":
    main()
