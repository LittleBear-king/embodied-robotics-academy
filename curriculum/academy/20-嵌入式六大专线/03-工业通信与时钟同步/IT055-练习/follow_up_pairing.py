from dataclasses import dataclass, replace
from itertools import permutations

Key = tuple[str, str, str, str, int, int]


@dataclass(frozen=True)
class Stamp:
    era: str
    value: int


@dataclass(frozen=True)
class Plan:
    key: Key
    start: int
    end: int
    source_era: str
    sink_era: str
    covered: bool = True


@dataclass(frozen=True)
class Row:
    key: Key
    at: int
    kind: str
    mode: str = ""
    origin: Stamp | None = None
    incoming: Stamp | None = None


@dataclass(frozen=True)
class Result:
    state: str
    pair: tuple[Stamp, Stamp] | None = None
    ready: int | None = None
    duplicates: int = 0
    off_window: int = 0
    unexpected: int = 0


def unique(rows):
    variants = {(r.mode, r.origin, r.incoming) for r in rows}
    if len(variants) > 1:
        return None, True, 0
    return min(rows, key=lambda r: r.at, default=None), False, max(0, len(rows)-1)


def snapshot(plan, rows, cutoff):
    if plan.start > plan.end:
        raise ValueError("reversed plan window")
    seen = [r for r in rows if r.key == plan.key and r.at <= cutoff]
    inside = [r for r in seen if plan.start <= r.at <= plan.end]
    off = len(seen)-len(inside)
    if any(r.kind not in ("sync", "follow") for r in inside):
        return Result("UNEXPECTED_KIND", off_window=off)
    sync, sync_clash, sd = unique([r for r in inside if r.kind == "sync"])
    follow_rows = [r for r in inside if r.kind == "follow"]
    follow, follow_clash, fd = unique(follow_rows)
    unexpected = len(follow_rows) if sync is not None and sync.mode == "one" else 0
    ignored = sd if unexpected else sd+fd

    def finish(state, pair=None, ready=None):
        return Result(state, pair, ready, ignored, off, unexpected)

    def missing(kind):
        if cutoff < plan.end:
            return finish("WAIT_" + kind)
        return finish(("MISSING_" if plan.covered else "UNKNOWN_") + kind)

    if sync_clash or (follow_clash and not unexpected):
        return finish("CONFLICT")
    if sync is None:
        return missing("SYNC")
    if sync.mode not in ("one", "two"):
        return finish("INVALID_MODE")
    if sync.incoming is None:
        return finish("MISSING_RX_STAMP")
    if sync.incoming.era != plan.sink_era:
        return finish("WRONG_CLOCK_ERA")
    if sync.mode == "one":
        origin, ready = sync.origin, sync.at
    else:
        if sync.origin is not None:
            return finish("INVALID_SHAPE")
        if follow is None:
            return missing("FOLLOW")
        if follow.mode or follow.incoming is not None:
            return finish("INVALID_SHAPE")
        origin = follow.origin
        ready = max(sync.at,follow.at)
    if origin is None:
        return finish("MISSING_TX_STAMP")
    if origin.era != plan.source_era:
        return finish("WRONG_CLOCK_ERA")
    return finish("READY", (origin,sync.incoming), ready)


def main():
    fixed = 0
    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    k = ("main","inner","A","port-2",3,8)
    plan = Plan(k,2,12,"tx-3","rx-5")
    send, receive = Stamp("tx-3",900), Stamp("rx-5",1030)
    sync = Row(k,5,"sync","two",incoming=receive)
    follow = Row(k,9,"follow",origin=send)
    one = replace(sync,mode="one",origin=send)
    exact = Result("READY",(send,receive),9)
    eq(snapshot(plan,[sync,follow],12), exact)
    eq(snapshot(plan,[follow,sync],12), exact)
    eq(snapshot(plan,[sync,follow],8).state, "WAIT_FOLLOW")
    eq(snapshot(plan,[sync,follow],9), exact)
    eq(snapshot(plan,[sync,replace(follow,at=11)],12).ready, 11)
    eq(snapshot(plan,[sync,replace(follow,at=11)],12).pair, (send,receive))
    first = replace(follow,at=3)
    eq(snapshot(plan,[sync,first],4).state, "WAIT_SYNC")
    eq(snapshot(plan,[sync,first],12), Result("READY",(send,receive),5))
    eq(snapshot(plan,[sync,replace(follow,at=12)],12).ready, 12)
    eq(snapshot(plan,[sync,replace(follow,at=13)],13), Result("MISSING_FOLLOW",off_window=1))
    eq(snapshot(plan,[follow],12).state, "MISSING_SYNC")
    eq(snapshot(replace(plan,covered=False),[sync],13).state, "UNKNOWN_FOLLOW")
    eq(snapshot(replace(plan,covered=False),[sync,follow],13), exact)
    eq(snapshot(plan,[sync,replace(follow,at=1)],12),Result("MISSING_FOLLOW",off_window=1))
    eq(snapshot(plan,[sync,follow,replace(follow,at=10)],12),replace(exact,duplicates=1))
    clash = replace(follow, at=10, origin=Stamp("tx-3",901))
    eq(snapshot(plan,[sync,follow,clash],9), exact)
    eq(snapshot(plan,[sync,follow,clash],12).state, "CONFLICT")
    eq(snapshot(plan,[one],12),Result("READY",(send,receive),5))
    eq(snapshot(plan,[one,follow,clash],12),Result("READY",(send,receive),5,unexpected=2))
    eq(snapshot(plan,[replace(one,origin=Stamp("tx-3",0))],12).pair[0].value, 0)
    eq(snapshot(plan,[replace(one,origin=None),follow],12).state, "MISSING_TX_STAMP")
    eq(snapshot(plan,[sync,replace(follow,origin=None)],12).state, "MISSING_TX_STAMP")
    eq(snapshot(plan,[replace(sync,incoming=None),follow],12).state, "MISSING_RX_STAMP")
    eq(snapshot(plan,[replace(sync,incoming=Stamp("rx-old",1030)),follow],12).state, "WRONG_CLOCK_ERA")
    eq(snapshot(plan,[sync,replace(follow,origin=Stamp("tx-old",900))],12).state, "WRONG_CLOCK_ERA")
    eq(snapshot(plan,[replace(sync,origin=send),follow],12).state, "INVALID_SHAPE")
    eq(snapshot(plan,[replace(sync,mode="other"),follow],12).state, "INVALID_MODE")
    for i,v in enumerate(("other","outer","B","port-1",2,24)):
        wrong = replace(follow,key=k[:i]+(v,)+k[i+1:])
        eq(snapshot(plan,[sync,wrong],12).state, "MISSING_FOLLOW")

    checked = 0
    for st in range(1,15):
        for ft in range(1,15):
            for cut in (4,9,12,14):
                batch = (replace(sync, at=st), replace(follow, at=ft))
                admitted = lambda t: t <= cut and 2 <= t <= 12
                if admitted(st) and admitted(ft):
                    expected = ("READY",max(st,ft))
                else:
                    expected = (("WAIT_" if cut < 12 else "MISSING_") +
                                ("FOLLOW" if admitted(st) else "SYNC"),None)
                for order in permutations(batch):
                    result = snapshot(plan,order,cut)
                    assert (result.state,result.ready) == expected
                    if result.pair:
                        assert result.pair == (send,receive)
                    checked += 1
    print("SYNTHETIC ONLY; no devices, clocks, or network accessed")
    print("normal pair:", exact.pair, "evidence ready on observation tick:", exact.ready)
    print(f"PASS: {fixed} fixed checks and {checked} timing/order contrasts")


if __name__ == "__main__":
    main()
