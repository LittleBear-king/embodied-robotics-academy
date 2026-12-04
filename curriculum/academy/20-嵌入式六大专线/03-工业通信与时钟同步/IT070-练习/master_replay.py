from itertools import product

GOOD = ("OP", "OP")
EXPECTED = 3


def decision(state, timing, work):
    if "BLOCKED" in (state, timing, work):
        return "REJECT"
    return "ADMIT" if (state, timing, work) == ("PASS",)*3 else "UNPROVEN"


def review(key, snapshots, returns, cutoff, horizon, covered):
    # All source marks and visibility marks are fictional integers.
    start = cutoff - 7
    state_rows = {tuple(states) for label, t, visible, states in snapshots
                  if label == key and t == start and t <= visible <= min(cutoff, horizon)}
    if len(state_rows) != 1:
        state = "UNKNOWN"
    else:
        states = next(iter(state_rows))
        state = ("BLOCKED" if any(s in ("INIT", "PREOP", "SAFEOP", "ERROR") for s in states)
                 else "PASS" if states == GOOD else "UNKNOWN")
    seen = {(t, count) for label, t, visible, count in returns
            if label == key and start <= t <= visible <= horizon}
    in_time = {(t, count) for t, count in seen if t <= cutoff}
    if in_time:
        timing = "PASS"
    elif horizon >= cutoff and covered:
        timing = "BLOCKED"
    else:
        timing = "UNKNOWN"
    counts = {c for _, c in in_time}
    work = ("UNKNOWN" if len(counts) != 1 or None in counts else
            "PASS" if EXPECTED in counts else "BLOCKED")
    return state, timing, work, decision(state, timing, work)


def main():
    k = ("lab", 7, 4, "group")
    old = ("lab", 6, 4, "group")
    later = ("lab", 7, 5, "group")
    s = (k, 5, 5, GOOD)
    r = (k, 10, 10, 3)
    ok = ("PASS",)*3 + ("ADMIT",)

    def q(ss=(s,), rs=(r,), h=12, c=True):
        return review(k, ss, rs, 12, h, c)

    cases = [
        (q(), ok),
        (q(rs=((k, 12, 12, 3),)), ok),
        (q(rs=((k, 13, 13, 3),), h=14), ("PASS","BLOCKED","UNKNOWN","REJECT")),
        (q(ss=((k, 5, 5, ("OP","SAFEOP")),)), ("BLOCKED","PASS","PASS","REJECT")),
        (q(ss=((k, 5, 5, ("OP",None)),)), ("UNKNOWN","PASS","PASS","UNPROVEN")),
        (q(ss=((old, 5, 5, GOOD),)), ("UNKNOWN","PASS","PASS","UNPROVEN")),
        (q(ss=((k, 6, 6, GOOD),)), ("UNKNOWN","PASS","PASS","UNPROVEN")),
        (q(ss=((k, 5, 13, GOOD),), h=14), ("UNKNOWN","PASS","PASS","UNPROVEN")),
        (q(ss=(s,s), rs=(r,r)), ok),
        (q(ss=(s,(k,5,6,("OP","ERROR")))), ("UNKNOWN","PASS","PASS","UNPROVEN")),
        (q(rs=((k,10,10,2),)), ("PASS","PASS","BLOCKED","REJECT")),
        (q(rs=((k,10,10,4),)), ("PASS","PASS","BLOCKED","REJECT")),
        (q(rs=((k,10,10,None),)), ("PASS","PASS","UNKNOWN","UNPROVEN")),
        (q(rs=(r,(k,11,11,2))), ("PASS","PASS","UNKNOWN","UNPROVEN")),
        (q(rs=()), ("PASS","BLOCKED","UNKNOWN","REJECT")),
        (q(rs=(),c=False), ("PASS","UNKNOWN","UNKNOWN","UNPROVEN")),
        (q(rs=(),h=11), ("PASS","UNKNOWN","UNKNOWN","UNPROVEN")),
        (q(rs=((old,10,10,3),(later,11,11,3))), ("PASS","BLOCKED","UNKNOWN","REJECT")),
        (q(rs=((k,10,14,3),)), ("PASS","BLOCKED","UNKNOWN","REJECT")),
        (q(rs=((k,10,14,3),),h=14), ok),
        (q(rs=((k,10,9,3),)), ("PASS","BLOCKED","UNKNOWN","REJECT")),
        (q(rs=((k,4,4,3),)), ("PASS","BLOCKED","UNKNOWN","REJECT")),
        (q(c=False), ok),
        (q(ss=((k,5,5,("INIT","OP")),), rs=((k,10,10,1),)),
         ("BLOCKED","PASS","BLOCKED","REJECT")),
    ]
    for i,(got,want) in enumerate(cases,1):
        if got != want:
            raise AssertionError((i,got,want))

    # Independent mask for all three status columns.
    masks = {"PASS": {True}, "BLOCKED": {False}, "UNKNOWN": {True,False}}
    grid = 0
    for stage, t, visible, count, h, complete, id_ok in product(
            (GOOD, ("SAFEOP","OP"), ("OP",None)), range(3,15), range(3,16),
            (None,2,3,4), range(8,16), (False,True), (False,True)):
        permitted = {(x,y) for x in range(5,13) for y in range(x,h+1)}
        op = {GOOD:"PASS", ("SAFEOP","OP"):"BLOCKED", ("OP",None):"UNKNOWN"}[stage]
        present = (t,visible) in permitted and id_ok
        tm = "PASS" if present else "BLOCKED" if complete and h >= 12 else "UNKNOWN"
        wc = {None:"UNKNOWN",2:"BLOCKED",3:"PASS",4:"BLOCKED"}[count] if present else "UNKNOWN"
        possible = {all(x) for x in product(*(masks[v] for v in (op,tm,wc)))}
        gate = {frozenset({True}):"ADMIT",frozenset({False}):"REJECT"}.get(
            frozenset(possible),"UNPROVEN")
        got = q(ss=((k,5,5,stage),), rs=((k if id_ok else old,t,visible,count),),
                h=h,c=complete)
        if got != (op,tm,wc,gate):
            raise AssertionError((stage,t,visible,count,h,complete,id_ok,got))
        grid += 1
    batch = []
    opportunities = (
        (GOOD, 10, 10, 3, True),
        (("OP","SAFEOP"), 10, 10, 3, True),
        (GOOD, 12, 12, 2, True),
        (GOOD, 13, 13, 3, True),
        (GOOD, None, None, None, False),
        (GOOD, 10, 14, 3, True),
        (("OP",None), 10, 10, 3, True),
        (GOOD, 12, 12, 3, True),
    )
    for index,(stage,t,seen_at,count,covered) in enumerate(opportunities):
        anchor = 20*index
        key = ("lab",7,index,"group")
        snapshots = [(key,anchor+5,anchor+5,stage)]
        returns = [] if t is None else [(key,anchor+t,anchor+seen_at,count)]
        cutoff = anchor+12
        batch.append(review(key,snapshots,returns,cutoff,cutoff,covered)[-1])
    totals = {status:batch.count(status) for status in ("ADMIT","REJECT","UNPROVEN")}
    if batch != ["ADMIT","REJECT","REJECT","REJECT","UNPROVEN","REJECT","UNPROVEN","ADMIT"]:
        raise AssertionError(batch)

    print("SYNTHETIC ONLY: fixed cycle review; no real clock, transport, or frames")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent prefix contrasts")
    print(f"8 planned cycles: admit={totals['ADMIT']} reject={totals['REJECT']} unproven={totals['UNPROVEN']}")


if __name__ == "__main__":
    main()
