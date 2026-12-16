from itertools import groupby, product
import json


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def interval(a, b, threshold):
    if a is None or b is None:
        return "M"
    ap, aq = a
    bp, bq = b
    dmin = max(0, ap - bq, bp - aq)
    dmax = max(abs(ap - bq), abs(aq - bp))
    return "P" if dmax <= threshold else "S" if dmin > threshold else "U"


def enumerate_grid(a, b, threshold):
    if a is None or b is None:
        return "M"
    votes = {abs(x - y) <= threshold for x in range(a[0], a[1] + 1)
             for y in range(b[0], b[1] + 1)}
    return "P" if votes == {True} else "S" if votes == {False} else "U"


def stream(frames, confirm):
    results, previous_era = [], None
    last, misses, active = None, 0, False
    for k, (era, symbol) in enumerate(frames):
        if era != previous_era:
            last, misses, active = None, 0, False
            previous_era = era
        if symbol == "M":
            misses += 1
            if misses == confirm:
                results.append(("LOSS", k - confirm + 1, k))
                active = True
        else:
            if active:
                results.append(("RECOVER", k, k))
            misses, active = 0, False
        if symbol in "PS":
            if symbol == "S" and last is not None and last[0] == "P":
                a = last[1]
                results.append(("DIRECT" if a + 1 == k else "BRACKET", a, k))
            last = symbol, k
    return sorted(results)


def batch(frames, confirm):
    results = []
    for _, group in groupby(enumerate(frames), key=lambda it: it[1][0]):
        rows = [(k, record[1]) for k, record in group]
        decisive = [row for row in rows if row[1] in {"P", "S"}]
        for (a, before), (b, after) in zip(decisive, decisive[1:]):
            if before + after == "PS":
                results.append(("DIRECT" if b - a == 1 else "BRACKET", a, b))

        segmented = [(flag, list(span)) for flag, span in
                     groupby(rows, key=lambda row: row[1] == "M")]
        for i, (missing, rows_in_run) in enumerate(segmented):
            if missing and len(rows_in_run) >= confirm:
                a = rows_in_run[0][0]
                results.append(("LOSS", a, a + confirm - 1))
                if i + 1 < len(segmented):
                    recovery = segmented[i + 1][1][0][0]
                    results.append(("RECOVER", recovery, recovery))
    return sorted(results)


def as_one_era(s):
    return [(0, x) for x in s]


def main():
    ranges = [None] + [(a, b) for a in range(-2, 3) for b in range(a, 3)]
    geometry = 0
    for a, b, radius in product(ranges, ranges, range(4)):
        require(interval(a, b, radius) == enumerate_grid(a, b, radius),
                f"geometry disagreement {a,b,radius}")
        geometry += 1
    traces = 0
    for text, cut, limit in product(product("PSUM", repeat=5), (0, 2, 3, 5), range(1, 4)):
        frames = [(int(k >= cut), x) for k, x in enumerate(text)]
        require(stream(frames, limit) == batch(frames, limit), f"trace disagreement {frames,limit}")
        traces += 1
    completions = 0
    for middle in range(6):
        times = set()
        for truth in product((0, 1), repeat=middle):
            seq = (1, *truth, 0)
            times.add(next(i for i, state in enumerate(seq) if state == 0))
            completions += 1
        require(times == set(range(1, middle + 2)), "first exit ambiguity")

    controls = (
        (stream(as_one_era("PS"), 2) == [("DIRECT", 0, 1)], "adjacent witness"),
        (stream(as_one_era("PMMS"), 2) ==
         [("BRACKET", 0, 3), ("LOSS", 1, 2), ("RECOVER", 3, 3)], "loss not exit"),
        (stream(as_one_era("PMMP"), 2) == [("LOSS", 1, 2), ("RECOVER", 3, 3)],
         "unknown gap does not prove event"),
        (stream(as_one_era("PMMUS"), 2) ==
         [("BRACKET", 0, 4), ("LOSS", 1, 2), ("RECOVER", 3, 3)], "recovered but uncertain"),
        (stream([(0, "P"), (1, "S")], 2) == [], "new era not an exit"),
        (stream([(0, "M"), (1, "M")], 2) == [], "old loss run cannot continue"),
        (stream(as_one_era("PMM"), 2) == [("LOSS", 1, 2)], "no invented recovery"),
        (interval((0, 0), (1, 1), 1) == "P", "touch boundary belongs to contact"),
        (interval((0, 0), (1, 2), 1) == "U", "straddles touch boundary"),
    )
    for ok, note in controls:
        require(ok, note)
    print(json.dumps({"geometry": geometry, "trace_replays": traces,
                      "latent_completions": completions, "controls": len(controls),
                      "evidence": "synthetic_paper"}, sort_keys=True))


if __name__ == "__main__":
    main()
