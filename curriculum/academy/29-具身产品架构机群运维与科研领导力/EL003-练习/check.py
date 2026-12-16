from dataclasses import dataclass

LIMIT = 4
SLOTS = {"L1": 1, "L2": 2, "L3": 3}

@dataclass(frozen=True)
class Request:
    ticket: str
    generation: int
    label: str
    issued: int
    version: int = 2


def canonical(request):
    if request.version != 2:
        raise ValueError("unsupported version")
    if request.generation < 1 or request.issued < 0 or not request.ticket:
        raise ValueError("bad request key or time")
    if request.label not in SLOTS:
        raise ValueError("unknown label")
    return request.ticket, request.generation, SLOTS[request.label], request.issued


def review(request, receipts, cutoff):
    ticket, generation, wanted, start = canonical(request)
    if cutoff < start:
        raise ValueError("cutoff earlier than issue")
    scoped = set()
    for key, gen, tick, kind, value in receipts:
        if (key, gen) != (ticket, generation) or tick > cutoff:
            continue
        if tick < start or kind not in ("seen","placed") or (kind == "seen" and value is not None):
            return "invalid-receipt"
        scoped.add((tick,kind,value))
    accepts = {tick for tick,kind,_ in scoped if kind == "seen"}
    results = {(tick,value) for tick,kind,value in scoped if kind == "placed"}
    if len(results) > 1:
        return "contradictory-placement"
    if results:
        tick, value = next(iter(results))
        if type(value) is not int or value not in SLOTS.values():
            return "invalid-slot"
        if not any(a < tick for a in accepts):
            return "missing-prior-receipt"
        if value != wanted:
            return "different-slot"
        return "paper-confirmed" if tick <= start+LIMIT else "late-paper-confirmation"
    if cutoff >= start+LIMIT:
        return "no-confirmation-at-cut"
    return "waiting-in-window"


def check(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got} != {expected}")
    print(f"{label}: {got}")


def reject(label, fn, expected):
    try:
        fn()
    except ValueError as exc:
        check(label,str(exc),expected)
    else:
        raise AssertionError(label)


def run():
    q = Request("P",2,"L1",10)
    seen = ("P",2,11,"seen",None)
    place = ("P",2,14,"placed",1)
    check("inclusive end slot", review(q,[seen,place],14), "paper-confirmed")
    check("permutation and repeat", review(q,[place,seen,place],14), "paper-confirmed")
    check("before deadline and only seen", review(q,[seen],13), "waiting-in-window")
    check("cutoff does not infer cancellation", review(q,[seen,place],13), "waiting-in-window")
    check("only seen at deadline", review(q,[seen],14), "no-confirmation-at-cut")
    check("old generation not a witness", review(q,[seen,("P",1,13,"placed",1)],14),
          "no-confirmation-at-cut")
    check("placed without earlier seen", review(q,[("P",2,14,"seen",None),place],14),
          "missing-prior-receipt")
    check("wrong slot is visible", review(q,[seen,("P",2,14,"placed",2)],14), "different-slot")
    check("zero-based value is invalid", review(q,[seen,("P",2,14,"placed",0)],14), "invalid-slot")
    check("two differing placements", review(q,[seen,place,("P",2,13,"placed",2)],14),
          "contradictory-placement")
    check("known late result", review(q,[seen,("P",2,15,"placed",1)],15),
          "late-paper-confirmation")
    reject("version not guessed",lambda: canonical(Request("P",2,"L1",10,1)),
           "unsupported version")
    reject("unknown label not normalized",lambda: canonical(Request("P",2,"l1",10)),
           "unknown label")

if __name__ == "__main__":
    run()
