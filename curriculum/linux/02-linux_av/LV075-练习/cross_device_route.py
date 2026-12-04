"""Paper model: no kernel, clock, network, media or real allocators."""
import argparse
import json
from dataclasses import dataclass, replace
from itertools import product


NAMES = """
pairwise-not-chain reverse-direction unknown-as-zero modifier-confusion
implicit-is-linear wrong-memory-domain wrong-plane-groups plane-too-short
plane-overlap allocation-group-change stale-import stale-completion
missing-adoption early-adoption old-lease copy-not-authorized copy-format-drift
copy-not-fresh copy-too-late copy-no-release copy-no-target-proof wrong-stamp copy-stale-source
""".split()
REASONS = {name: 231 + i for i, name in enumerate(NAMES)}


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


# (format, modifier, Y/UV object grouping, memory-domain label)
TYPES = {
    "T": ("NV12", "tile-q", (0, 0), "local-q"),
    "L": ("NV12", "linear", (0, 0), "common"),
    "S": ("NV12", "linear", (0, 1), "common"),
}
A, B, C = (frozenset("TL"), frozenset("TS"), frozenset("LS"))
REVERSE_B, REVERSE_A = frozenset("S"), frozenset("L")
AB_SCOPE = ("cell-q", 7, "A", "B", "preview")
BC_SCOPE = ("cell-q", 7, "B", "C", "preview")
SOURCE = ("A", 7, "x41", 2)
TARGET = ("B", 7, "y92", 1)
SEMANTICS = ("NV12", 6, 4, "limited", "matrix-q", "uv", "crop-all")
ORDER = ("source", "import", "dependency", "adoption", "return")


def candidates(*sets):
    # Missing is not the same input as a complete empty inventory.
    if any(s is None for s in sets):
        return None
    return frozenset.intersection(*sets)


def require_candidate(known, reason):
    need(known is not None, "unknown-as-zero")
    need(bool(known), reason)


def exact_type(expected, observed):
    need(observed[1] is not None, "implicit-is-linear")
    need(observed[0:2] == expected[0:2], "modifier-confusion")
    need(observed[3] == expected[3], "wrong-memory-domain")
    need(observed[2] == expected[2], "wrong-plane-groups")


@dataclass(frozen=True)
class Plane:
    obj: int
    off: int
    active: int
    stride: int
    rows: int


@dataclass(frozen=True)
class Surface:
    kind: str
    caps: tuple
    rows: tuple


L = Surface("L", (56,), (Plane(0, 0, 6, 8, 4), Plane(0, 36, 6, 8, 2)))
S = Surface("S", (32, 16), (Plane(0, 0, 6, 8, 4), Plane(1, 0, 6, 8, 2)))


def row_end(plane):
    need(plane.off >= 0 and plane.rows > 0 and plane.active > 0 and
         plane.stride >= plane.active, "plane-too-short")
    return plane.off + (plane.rows - 1)*plane.stride + plane.active


def layout(surface):
    # Linear fixtures only; opaque tiled bytes are never interpreted by this model.
    need(surface.kind in ("L", "S"), "modifier-confusion")
    need(tuple(p.obj for p in surface.rows) == TYPES[surface.kind][2] and
         len(surface.caps) == max(p.obj for p in surface.rows) + 1,
         "wrong-plane-groups")
    # Fixture contract reserves the intervening padding as well.
    ends = tuple(row_end(p) for p in surface.rows)
    for p, end in zip(surface.rows, ends):
        need(end <= surface.caps[p.obj], "plane-too-short")
    p, q = surface.rows
    if p.obj == q.obj:
        need(ends[0] <= q.off or ends[1] <= p.off, "plane-overlap")
    logical = sum(p.active * p.rows for p in surface.rows)
    return {"objects": surface.caps, "ends": ends, "logical_bytes": logical,
            "allocated_bytes": sum(surface.caps), "excluded_bytes": sum(surface.caps)-logical}


def verify_allocation(request_kind, post_kind, surface):
    # The fixture asked for one exact type, not a set of alternative layouts.
    need(TYPES[request_kind][2] == TYPES[post_kind][2], "allocation-group-change")
    exact_type(TYPES[request_kind], TYPES[post_kind])
    need(surface.kind == post_kind, "allocation-group-change")
    return layout(surface)


@dataclass(frozen=True)
class Receipt:
    stage: str
    scope: tuple
    object: tuple
    stamp: int


def receipts(scope, obj, times=(3, 4, 5, 7, 8)):
    return tuple(Receipt(stage, scope, obj, stamp) for stage, stamp in zip(ORDER, times))


def proof(scope, obj, events, *, prior_released=True):
    actual = {}
    for event in events:
        need(event.stage in ORDER and event.stage not in actual, "wrong-stamp")
        need(event.scope == scope, "wrong-stamp")
        reason = {"import": "stale-import", "dependency": "stale-completion",
                  "source": "stale-completion"}.get(event.stage, "wrong-stamp")
        need(event.object == obj, reason)
        actual[event.stage] = event.stamp
    need("adoption" in actual, "missing-adoption")
    need(set(actual) == set(ORDER), "wrong-stamp")
    need(prior_released, "old-lease")
    timeline = tuple(actual[k] for k in ORDER)
    # Synthetic event ordinals, not timestamps; each is a new causal receipt.
    need(all(a < b for a, b in zip(timeline, timeline[1:])), "early-adoption")
    return timeline


GATES = ("authorized", "semantics", "ready", "source_readable", "new_object",
         "old_released", "target_route", "cleanup_known")
COSTS = (4, 6, 3, 2)


@dataclass(frozen=True)
class Copy:
    source: tuple = SOURCE
    target: tuple = TARGET
    target_semantics: tuple = SEMANTICS
    source_readable: bool = True
    authorized: bool = True
    ready: bool = True
    old_released: bool = True
    cleanup_known: bool = True
    target_route: bool = True
    target_events: tuple = receipts(BC_SCOPE, TARGET, (9, 10, 12, 14, 15))
    remaining: int = 15


def copy_plan(spec):
    need(spec.authorized, "copy-not-authorized")
    need(spec.source == SOURCE, "copy-stale-source")
    need(spec.target_semantics == SEMANTICS, "copy-format-drift")
    need(spec.ready and spec.source_readable, "copy-not-authorized")
    # Allocator + epoch + object identify storage; revision alone is not new storage.
    need(spec.source[:3] != spec.target[:3] and spec.target[1] == BC_SCOPE[1] and
         spec.target[0] == BC_SCOPE[2], "copy-not-fresh")
    need(spec.old_released and spec.cleanup_known, "copy-no-release")
    need(spec.target_route and "S" in candidates(B, C) and bool(spec.target_events),
         "copy-no-target-proof")
    verify_allocation("S", "S", S)
    timeline = proof(BC_SCOPE, spec.target, spec.target_events)
    need(spec.remaining >= sum(COSTS), "copy-too-late")
    return spec.target, timeline


def sweeps():
    all_sets = [frozenset(k for k, yes in zip("TLS", vector) if yes)
                for vector in product((False, True), repeat=3)]
    ct = cr = cf = 0
    for first, second, third in product(all_sets, repeat=3):
        independent = frozenset(k for k in "TLS"
                                if k in first and k in second and k in third)
        need(candidates(first, second, third) == independent, "set sweep")
        ct += 1
    for off, active, stride, rows in product(range(4), range(1, 5), range(1, 7), range(1, 7)):
        p = Plane(0, off, active, stride, rows)
        if active <= stride:
            coords = {off + y*stride + x for x in range(active) for y in range(rows)}
            need(row_end(p) == max(coords) + 1 and len(coords) == active*rows, "row sweep")
        else:
            try:
                row_end(p)
            except Refused as exc:
                need(str(exc) == "plane-too-short", "row sweep wrong reason")
            else:
                raise Refused("row sweep expected refusal")
        cr += 1
    for flags in product((False, True), repeat=len(GATES)):
        permit, semantic, ready, read, fresh, released, route, cleanup = flags
        result = []
        for budget in (14, 15, 16):
            case = Copy(authorized=permit, ready=ready, source_readable=read,
                        target_semantics=SEMANTICS if semantic else SEMANTICS[:-1],
                        target=TARGET if fresh else SOURCE, old_released=released,
                        target_route=route, cleanup_known=cleanup, remaining=budget)
            try:
                copy_plan(case)
            except Refused:
                result.append(False)
            else:
                result.append(True)
        blocked = any(not enabled for enabled in flags)
        need(result == ([False, False, False] if blocked else [False, True, True]), "fallback sweep")
        cf += 1
    return {"set_triplets": ct, "row_extents": cr, "fallback_masks": cf}


def evidence():
    target, target_timeline = copy_plan(Copy())
    try:
        copy_plan(Copy(remaining=14))
    except Refused as exc:
        short = str(exc) != "copy-too-late"
    else:
        short = True
    surface = verify_allocation("S", "S", S)
    need("T" in candidates(A,B), "first route")
    exact_type(TYPES["T"], TYPES["T"])
    return {
        "negotiation": {"ab": sorted(candidates(A,B)), "bc": sorted(candidates(B,C)),
                        "ac": sorted(candidates(A,C)), "abc": sorted(candidates(A,B,C)),
                        "ba": sorted(candidates(REVERSE_B,REVERSE_A)), "scope": AB_SCOPE,
                        "unknown": "unknown" if candidates(A, None, C) is None else "incorrect"},
        "layout": {"L": verify_allocation("L", "L", L), "S": surface},
        "direct": {"same_object": SOURCE, "timeline": proof(AB_SCOPE,SOURCE,receipts(AB_SCOPE,SOURCE)),
                   "application_copy_bytes": 0, "physical_traffic": "unmeasured",
                   "until_return": "leased"},
        "fallback": {"source": SOURCE, "target": target, "target_scope": BC_SCOPE, "target_timeline": target_timeline,
                     "remaining": {"exact": target == TARGET, "short": short},
                     "ticks": sum(COSTS), "logical_payload": surface["logical_bytes"],
                     "known_copy_bytes": surface["logical_bytes"],
                     "known_read_plus_write_bytes": 2*surface["logical_bytes"]},
        "grids": sweeps(),
    }


def counterexample(name):
    obs = TYPES["L"]
    stages = receipts(AB_SCOPE, SOURCE)
    if name == "pairwise-not-chain":
        need(all((candidates(A,B), candidates(B,C), candidates(A,C))), "broken fixture")
        require_candidate(candidates(A,B,C), name)
    elif name == "reverse-direction":
        require_candidate(candidates(REVERSE_B,REVERSE_A), name)
    elif name == "unknown-as-zero":
        require_candidate(candidates(A,None,C), "unexpected empty")
    elif name == "modifier-confusion":
        exact_type(TYPES["T"], obs)
    elif name == "implicit-is-linear":
        exact_type(obs, (obs[0], None, obs[2], obs[3]))
    elif name == "wrong-memory-domain":
        exact_type(obs, (obs[0], obs[1], obs[2], "local-other"))
    elif name == "wrong-plane-groups":
        exact_type(obs, TYPES["S"])
    elif name == "plane-too-short":
        layout(replace(S, caps=(32,13)))
    elif name == "plane-overlap":
        layout(replace(L, rows=(L.rows[0], replace(L.rows[1],off=28))))
    elif name == "allocation-group-change":
        verify_allocation("L","S",S)
    elif name == "stale-import":
        proof(AB_SCOPE,SOURCE,tuple(replace(e,object=("A",6,"x41",2)) if e.stage=="import" else e for e in stages))
    elif name == "stale-completion":
        proof(AB_SCOPE,SOURCE,tuple(replace(e,object=("A",7,"x41",1)) if e.stage=="dependency" else e for e in stages))
    elif name == "missing-adoption":
        proof(AB_SCOPE,SOURCE,tuple(e for e in stages if e.stage!="adoption"))
    elif name == "early-adoption":
        proof(AB_SCOPE,SOURCE,receipts(AB_SCOPE,SOURCE,(3,4,7,5,8)))
    elif name == "old-lease":
        proof(AB_SCOPE,SOURCE,stages,prior_released=False)
    elif name == "wrong-stamp":
        proof(AB_SCOPE,SOURCE,tuple(replace(e,scope=BC_SCOPE) if e.stage=="return" else e for e in stages))
    else:
        changes = {
            "copy-not-authorized": {"authorized": False},
            "copy-format-drift": {"target_semantics": ("NV12",6,4,"full","matrix-q","uv","crop-all")},
            "copy-not-fresh": {"target": (*SOURCE[:3],3)},
            "copy-too-late": {"remaining": 14},
            "copy-no-release": {"old_released": False},
            "copy-no-target-proof": {"target_events": ()},
            "copy-stale-source": {"source": (*SOURCE[:3],1)},
        }
        copy_plan(replace(Copy(), **changes[name]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true")
    mode.add_argument("--reject", choices=NAMES)
    args = parser.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(), sort_keys=True, separators=(",",":")))
            return 0
        counterexample(args.reject)
    except Refused as exc:
        if str(exc) == args.reject:
            print("REJECT", str(exc))
            return REASONS[str(exc)]
        print("UNVERIFIED", str(exc))
        return 70
    print("UNEXPECTED_ACCEPT", args.reject)
    return 70


if __name__ == "__main__":
    raise SystemExit(main())
