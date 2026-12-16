import json

DAG = (("prep", ()), ("red", ("prep",)), ("blue_one", ("prep",)),
       ("blue_two", ("blue_one",)), ("join", ("red", "blue_two")))
BASE = {"prep": 2, "red": 6, "blue_one": 4, "blue_two": 4, "join": 2}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def model(durations):
    ends, starts, parents = {}, {}, {}
    for stage, deps in DAG:
        require(type(durations[stage]) is int and durations[stage] > 0, "duration")
        start = max((ends[d] for d in deps), default=0)
        starts[stage] = start
        ends[stage] = start + durations[stage]
        parents[stage] = tuple(d for d in deps if ends[d] == start)
    route = lambda n: [(n,)] if not parents[n] else [
        path + (n,) for parent in parents[n] for path in route(parent)
    ]
    return starts, ends, route("join")


def inspect(starts, ends):
    required = {stage for stage, _ in DAG}
    require(set(starts) == set(ends) == required, "missing phase")
    gaps = {}
    for stage, deps in DAG:
        earliest = max((ends[d] for d in deps), default=0)
        require(ends[stage] > starts[stage] >= earliest, "invalid order")
        if starts[stage] > earliest:
            gaps[stage] = starts[stage] - earliest
    return gaps


def main():
    cases = {"base": BASE, "red_less": dict(BASE, red=4),
             "blue_less_one": dict(BASE, blue_one=3),
             "tie": dict(BASE, blue_one=2),
             "beyond_tie": dict(BASE, blue_one=1),
             "both_after_tie": dict(BASE, blue_one=1, red=5)}
    report = {}
    for name, durations in cases.items():
        starts, ends, routes = model(durations)
        independent = 4 + max(durations["red"], durations["blue_one"]+4)
        require(ends["join"] == independent and inspect(starts, ends) == {}, name)
        report[name] = [ends["join"], sorted(routes)]
    require([report[k][0] for k in cases] == [12,12,11,10,10,9], "total")
    require(len(report["tie"][1]) == 2 and len(report["beyond_tie"][1]) == 1,
            "critical shift")
    starts, ends, _ = model(BASE)
    require(inspect(dict(starts, join=12), dict(ends, join=14)) == {"join": 2}, "gap")
    for s,e,tag in ((dict(starts,join=9), ends, "invalid order"),
                    ({k:v for k,v in starts.items() if k != "red"}, ends, "missing phase")):
        try:
            inspect(s,e)
        except ValueError as exc:
            require(str(exc) == tag, "refusal")
        else:
            raise ValueError("must reject")
    print(json.dumps({"scenarios": report, "unassigned_gap": 2}, sort_keys=True))


if __name__ == "__main__":
    main()
