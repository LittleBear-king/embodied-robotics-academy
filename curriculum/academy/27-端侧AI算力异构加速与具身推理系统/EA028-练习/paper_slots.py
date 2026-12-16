import json

CASES = ((2,4,6,8,10), (1,3), (1,3), (5,7))
EXPECTED = (30, 4, 4, 12)


def require(ok, tag):
    if not ok:
        raise ValueError(tag)


def new_slot(capacity):
    return {"data": [99] * capacity, "seq": 0, "length": 0}


def write(slot, raw):
    require(0 < len(raw) <= len(slot["data"]), "capacity")
    for i, value in enumerate(raw):
        slot["data"][i] = value
    slot["seq"] += 1
    slot["length"] = len(raw)
    return slot["seq"], slot["length"]


def snapshot(slot, receipt):
    require(receipt == (slot["seq"], slot["length"]) and slot["seq"] > 0,
            "receipt")
    return tuple(slot["data"][i] for i in range(slot["length"]))


def denied(fn, reason):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == reason, "wrong refusal")
    else:
        raise ValueError("invalid case accepted")


def main():
    fixed = new_slot(5)
    lab_alias = fixed["data"]
    cumulative_fresh = 0
    reports = []
    recorded = []
    for raw, want in zip(CASES, EXPECTED):
        fresh = new_slot(len(raw))
        cumulative_fresh += len(raw)
        r0 = write(fresh, raw)
        r1 = write(fixed, raw)
        observed = snapshot(fixed, r1)
        require(observed == tuple(raw) == snapshot(fresh, r0), "input witness")
        require(sum(observed) == sum(raw) == want, "hand result")
        require(fixed["data"] is lab_alias, "same slab")
        reports.append((r1[0], r1[1], sum(observed), sum(lab_alias)))
        recorded.append(observed)
    require(reports == [(1,5,30,30), (2,2,4,28), (3,2,4,28), (4,2,12,36)],
            "stale suffix witness")
    require(recorded[1] == recorded[2] != recorded[3] and lab_alias[0] == 5,
            "repeat and owned snapshot")
    denied(lambda: snapshot(fixed, (2,2)), "receipt")
    denied(lambda: snapshot(fixed, (4,5)), "receipt")
    before = (tuple(fixed["data"]), fixed["seq"], fixed["length"])
    denied(lambda: write(fixed, (1,2,3,4,5,6)), "capacity")
    require(before == (tuple(fixed["data"]), fixed["seq"], fixed["length"]),
            "refusal unchanged")
    require(cumulative_fresh == 11, "hand capacity count")
    print(json.dumps({"rows": reports, "logical_allocations": [4,1],
                      "cumulative_reserved": [cumulative_fresh,5]}, sort_keys=True))


if __name__ == "__main__":
    main()
