import json
from fractions import Fraction

DIRECTIONS = {"outbound", "return"}
SHARED = (("send", (), "outbound", 0, 3, 6, 8),
          ("step1", ("send",), "local", 3, 6, 0, 0))
KEPT = SHARED + (("step2", ("step1",), "local", 6, 8, 0, 0),
                 ("receive", ("step2",), "return", 8, 10, 2, 4))
ROUND = SHARED + (("middle_back", ("step1",), "return", 6, 9, 4, 6),
                  ("middle_send", ("middle_back",), "outbound", 9, 12, 4, 6),
                  ("step2", ("middle_send",), "local", 12, 14, 0, 0),
                  ("receive", ("step2",), "return", 14, 16, 2, 4))


def require(ok, tag):
    if not ok:
        raise ValueError(tag)


def audit(rows):
    ends = {}
    result = {k: {"count": 0, "payload": 0, "carried": 0} for k in sorted(DIRECTIONS)}
    for name, deps, direction, start, end, payload, moved in rows:
        require(name not in ends, "duplicate")
        require(0 <= start < end, "interval")
        require(all(d in ends for d in deps), "dependency identity")
        require(all(ends[d] <= start for d in deps), "too early")
        require(direction in DIRECTIONS | {"local"}, "direction")
        if direction == "local":
            require(payload == moved == 0, "local boundary")
        else:
            require(0 < payload <= moved, "byte accounting")
            result[direction]["count"] += 1
            result[direction]["payload"] += payload
            result[direction]["carried"] += moved
        ends[name] = end
    require("receive" in ends, "missing endpoint")
    return result, ends["receive"]


def coverage(intervals):
    # Independent exact set enumeration for tiny integer tick windows.
    return len({tick for a,b in intervals for tick in range(a,b)})


def rejects(rows, code):
    try:
        audit(rows)
    except ValueError as exc:
        require(str(exc) == code, "wrong refusal")
    else:
        raise ValueError("missing refusal")


def main():
    kept, t0 = audit(KEPT)
    returned, t1 = audit(ROUND)
    carried = [sum(v["carried"] for v in q.values()) for q in (kept, returned)]
    require(carried == [12, 24] and (t0,t1) == (10,16), "hand totals")
    require([sum(v["count"] for v in q.values()) for q in (kept, returned)]
            == [2, 4], "boundary counts")
    require(kept["outbound"]["payload"] == 6 and kept["return"]["payload"] == 2,
            "directional payload")
    intervals = ((0,3), (2,5), (6,8))
    additive = sum(b-a for a,b in intervals)
    require(additive == 8 and coverage(intervals) == 7, "overlap witness")
    rejects(KEPT[:-1] + (("receive", ("step2",), "return", 7,10,2,4),), "too early")
    rejects(KEPT[:-1] + (("receive", ("other-run-step2",), "return", 8,10,2,4),),
            "dependency identity")
    rejects(KEPT[:-1] + (("receive", ("step2",), "return", 8,10,5,4),),
            "byte accounting")
    print(json.dumps({"kept": kept, "round": returned, "ready_ticks": [t0,t1],
                      "relative_units": [str(Fraction(x,8)) for x in carried],
                      "overlap": [additive, coverage(intervals)]}, sort_keys=True))


if __name__ == "__main__":
    main()
