LAYERS = ("received", "ordered", "sealed", "displayed")
BASE = dict.fromkeys(LAYERS, "blue")
WORLDS = {
    "no-change": ("blue","blue","blue","blue"),
    "ordering-story": ("blue","yellow","yellow","yellow"),
    "seal-story": ("blue","blue","yellow","yellow"),
    "display-story": ("blue","blue","blue","yellow"),
    "early-then-corrected-story": ("yellow","blue","blue","yellow"),
}


def inspect(records, ticket="P", version=2, cut=10):
    found = {k:set() for k in LAYERS}
    for name,v,t,layer,value in records:
        if name != ticket or v != version or t > cut:
            continue
        if layer not in found or value not in ("blue","yellow"):
            raise ValueError("invalid paper observation")
        found[layer].add(value)
    return {k: None if not vals else "conflict" if len(vals) > 1 else next(iter(vals))
            for k,vals in found.items()}


def report(records):
    states = inspect(records)
    gaps = tuple(k for k in LAYERS if states[k] in (None,"conflict"))
    valid = {k:v for k,v in states.items() if k not in gaps}
    mismatches = tuple(k for k in LAYERS if k in valid and valid[k] != BASE[k])
    boundary = None
    for k in LAYERS:
        if k in gaps:
            break
        if k in mismatches:
            boundary = k
            break
    possible = tuple(name for name, world in WORLDS.items()
                     if all(world[LAYERS.index(k)] == v for k,v in valid.items()))
    return gaps, mismatches, boundary, possible


def rec(layer, color, n="P", v=2, t=10):
    return n,v,t,layer,color


def check(name, got, want):
    if got != want:
        raise AssertionError(f"{name}: {got!r} != {want!r}")
    print(f"{name}: {got}")


def run():
    tail = [rec("displayed","yellow")]
    check("same outward symptom fits four classroom stories", len(report(tail)[3]),4)
    check("tail alone does not localize",report(tail)[2],None)
    pair = [rec("received","blue"),rec("ordered","blue")]
    check("two preceding layers exclude some stories",report(pair+tail)[3],
          ("seal-story","display-story"))
    check("gap prevents naming a boundary",report(pair+tail)[2],None)
    complete = pair+[rec("sealed","yellow")]+tail
    check("first evidenced deviation",report(complete),
          ((),("sealed","displayed"),"sealed",("seal-story",)))
    check("duplicates and shuffle are idempotent",report(complete[::-1]+complete),report(complete))
    unrelated = [rec("sealed","blue",v=1),rec("sealed","blue",t=11),rec("sealed","blue",n="Q")]
    check("old, late and other records excluded",report(complete+unrelated),report(complete))
    conflict = complete+[rec("sealed","blue")]
    check("conflict remains visible",inspect(conflict)["sealed"],"conflict")
    check("conflict blocks scoped localization",report(conflict)[2],None)
    check("empty candidate set means catalog insufficient",
          report([rec("received","yellow"),rec("ordered","yellow")])[3],())
    check("valid outlet does not erase earlier mismatches",
          report([rec("received","yellow"),rec("displayed","blue")])[1],("received",))

if __name__ == "__main__":
    run()
