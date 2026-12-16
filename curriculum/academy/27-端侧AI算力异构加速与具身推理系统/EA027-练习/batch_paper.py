import json

SAMPLES = {"a": (2,), "b": (1,2,3,4,5), "c": (7,), "d": (-1,2,4,8,16)}
SOURCE_ORDER = tuple(SAMPLES)
EXPECTED = (2, 15, 7, 29)
PLANS = {"whole": (SOURCE_ORDER,), "adjacent": (("a","b"), ("c","d")),
         "by_length": (("a","c"), ("b","d"))}


def require(ok, tag):
    if not ok:
        raise ValueError(tag)


def execute(groups, overhead, include_padding=False):
    require(all(groups) and set(sum(groups, ())) == set(SAMPLES)
            and len(sum(groups, ())) == len(SAMPLES), "partition")
    slots = 0
    emitted = []
    for group in groups:
        width = max(len(SAMPLES[key]) for key in group)
        slots += len(group)*width
        for key in group:
            value = SAMPLES[key]
            padded = value + (9,)*(width-len(value))
            emitted.append((key, sum(padded if include_padding else padded[:len(value)])))
    mapping = dict(emitted)
    restored = tuple(mapping[key] for key in SOURCE_ORDER)
    return slots, slots + overhead*len(groups), restored, tuple(v for _,v in emitted)


def partitions(keys):
    if not keys:
        yield ()
    else:
        a, *rest = keys
        for groups in partitions(rest):
            yield ((a,),) + groups
            for i in range(len(groups)):
                yield groups[:i] + ((a,) + groups[i],) + groups[i+1:]


def main():
    rows = {name: execute(plan, 2) for name, plan in PLANS.items()}
    require({k: v[:2] for k,v in rows.items()} ==
            {"whole": (20,22), "adjacent": (20,24), "by_length": (12,16)}, "hand")
    require(all(v[2] == EXPECTED for v in rows.values()), "semantic equality")
    require(rows["by_length"][3] != EXPECTED, "restore needed")
    require(execute(PLANS["whole"], 2, True)[2] != EXPECTED, "mask needed")
    try:
        execute((("a","a"), ("b","c","d")), 2)
    except ValueError as e:
        require(str(e) == "partition", "duplicate reason")
    else:
        raise ValueError("duplicate missed")
    all_plans = list(partitions(SOURCE_ORDER))
    require(len(all_plans) == len(set(all_plans)) == 15, "finite partitions")
    minima = [min(execute(p,h)[1] for p in all_plans) for h in (2,8,9)]
    require(minima == [16,28,29], "overhead boundary")
    require(execute(PLANS["whole"],8)[1] == execute(PLANS["by_length"],8)[1],
            "tie")
    print(json.dumps({"rows": rows, "partitions": len(all_plans),
                      "overhead_minima": minima}, sort_keys=True))


if __name__ == "__main__":
    main()
