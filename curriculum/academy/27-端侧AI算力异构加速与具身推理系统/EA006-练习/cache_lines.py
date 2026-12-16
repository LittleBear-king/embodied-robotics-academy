"""Toy integer line model; no actual memory reads, CPU timing or probes."""


def need(ok, why):
    if not ok:
        raise ValueError(why)


def trace(offsets, line_width, sets, limit):
    need(type(line_width) is int and line_width > 0, "line width")
    need(type(sets) is int and sets > 0, "set count")
    need(type(limit) is int and limit > 0, "limit")
    tags = [None] * sets
    result = []
    for offset in offsets:
        need(type(offset) is int and 0 <= offset < limit, "offset")
        block, inside = divmod(offset, line_width)
        tag, group = divmod(block, sets)
        hit = tags[group] == tag
        tags[group] = tag
        result.append((block, inside, group, tag, hit))
    return result


def main():
    original = trace([0, 1, 2, 3, 4, 5], 4, 2, 32)
    need(original == [(0, 0, 0, 0, False), (0, 1, 0, 0, True), (0, 2, 0, 0, True),
                      (0, 3, 0, 0, True), (1, 0, 1, 0, False), (1, 1, 1, 0, True)],
         "sequential witness")
    conflict = trace([0, 8, 0, 8], 4, 2, 32)
    separate = trace([0, 4, 0, 4], 4, 2, 32)
    expanded = trace([0, 8, 0, 8], 4, 3, 32)
    need([r[-1] for r in conflict] == [False, False, False, False], "conflict")
    need([r[-1] for r in separate] == [False, False, True, True], "separate sets")
    need([r[-1] for r in expanded] == [False, False, True, True], "changed mapping")
    wider = trace([0, 1, 2, 3, 4, 5], 8, 2, 32)
    need(sum(row[-1] for row in wider) == 5, "line-width sensitivity")
    for args, reason in [
        (([32], 4, 2, 32), "offset"),
        (([0], 0, 2, 32), "line width"),
        (([0], 4, 0, 32), "set count"),
    ]:
        try:
            trace(*args)
        except ValueError as err:
            need(str(err) == reason, "wrong rejection")
        else:
            raise RuntimeError("bad fixture accepted")
    print("width 4, sets 2: sequential hits 4/6; width 8 yields 5/6")
    print("same 2 distinct lines: conflict hits 0/4, separate hits 2/4")
    print("change set count for conflict trace: hits 2/4; invalid inputs rejected")
    print("authored offsets only; no CPU, OS, system memory, network or timing probes")


if __name__ == "__main__":
    main()
