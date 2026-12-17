"""WM014 paper lane counters: independent nested and flat audits, no simulator."""
from itertools import product


def need(condition, clue):
    if not condition:
        raise RuntimeError(clue)


def check(inputs):
    initial, adds, valid, resets = inputs
    b, t = len(initial), len(adds)
    f = len(initial[0]) if b else 0
    if not b or not t or not f or len(valid) != t or len(resets) != t:
        raise ValueError("invalid declared axes")
    if any(len(row) != f for row in initial):
        raise ValueError("ragged initial feature axis")
    if any(len(s) != b or any(len(row) != f for row in s) for s in adds):
        raise ValueError("invalid time/lane/feature values")
    if any(len(mask) != b for mask in (*valid, *resets)):
        raise ValueError("invalid time/lane mask axes")
    if any(type(q) is not bool for mask in (*valid, *resets) for q in mask):
        raise ValueError("non-Boolean mask")
    if any(type(x) is not int or x < 0
           for row in (*initial, *(row for step in adds for row in step)) for x in row):
        raise ValueError("non-counter values")
    return t, b, f


def nested(inputs):
    _, _, f = check(inputs)
    initial, adds, valid, resets = inputs
    carry = list(initial)
    trace = []
    for i, step in enumerate(adds):
        observed = []
        for j, amount in enumerate(step):
            if not valid[i][j]:
                observed.append(None)
                continue
            baseline = (0,) * f if resets[i][j] else carry[j]
            carry[j] = tuple(x + y for x, y in zip(baseline, amount))
            observed.append(carry[j])
        trace.append(tuple(observed))
    return tuple(trace), tuple(carry)


def flat(inputs):
    t, b, f = check(inputs)
    initial, adds, valid, resets = inputs
    # Time-major contiguous representation only for this offline lab.
    delta = tuple(v for s in adds for row in s for v in row)
    enabled = tuple(v for s in valid for v in s)
    clear = tuple(v for s in resets for v in s)
    out = [0] * (t * b * f)
    final = [0] * (b * f)
    for lane in range(b):
        for feat in range(f):
            count = initial[lane][feat]
            for step in range(t):
                i = step * b + lane
                j = i * f + feat
                if enabled[i]:
                    count = delta[j] + (0 if clear[i] else count)
                    out[j] = count
            final[lane * f + feat] = count
    trace = tuple(tuple(
        tuple(out[(step * b + lane) * f + feat] for feat in range(f))
        if enabled[step * b + lane] else None
        for lane in range(b)) for step in range(t))
    readings = tuple(tuple(final[lane * f + feat] for feat in range(f))
                     for lane in range(b))
    return trace, readings


def permute(inputs, order):
    initial, adds, valid, resets = inputs
    return (tuple(initial[j] for j in order),
            tuple(tuple(s[j] for j in order) for s in adds),
            tuple(tuple(s[j] for j in order) for s in valid),
            tuple(tuple(s[j] for j in order) for s in resets))


def transpose_square(inputs):
    initial, adds, valid, resets = inputs
    return initial, tuple(zip(*adds)), tuple(zip(*valid)), tuple(zip(*resets))


def rejected(inputs):
    for method in (nested, flat):
        try:
            method(inputs)
        except ValueError:
            continue
        raise RuntimeError("bad shape escaped")


def main():
    fixture = (
        ((7, 0), (1, 9)),
        (((1, 2), (90, 90)), ((4, 5), (0, 3)), ((91, 91), (0, 0))),
        ((True, False), (True, True), (False, True)),
        ((False, True), (True, False), (False, True)),
    )
    target = ((((8, 2), None), ((4, 5), (1, 12)), (None, (0, 0))), ((4, 5), (0, 0)))
    actual = nested(fixture)
    need(actual == flat(fixture) == target, "worked example")
    trace, final = actual
    rows = [lane for step in trace for lane in step if lane is not None]
    need(len(rows) == 4 and sum(map(sum, rows)) == 32, "lane denominator and true zero")
    print("paper trace:", trace)
    print("final:", final, "; valid-reading count:", len(rows), "; recorded total:", 32)

    count = 0
    square_delta = (((2, 0), (1, 3)), ((4, 1), (2, 0)))
    for mask, resets in product(product((False, True), repeat=4), repeat=2):
        square = (((1, 6), (5, 2)), square_delta,
                  (mask[:2], mask[2:]), (resets[:2], resets[2:]))
        a, b = nested(square), flat(square)
        need(a == b, "square exhaustive mismatch")
        want = tuple(tuple(reversed(step)) for step in a[0]), tuple(reversed(a[1]))
        need(flat(permute(square, (1, 0))) == want, "independent lane permutation")
        count += 1

    square = (((1, 6), (5, 2)), square_delta,
              ((True, True), (True, True)), ((False, False), (False, False)))
    check(square)
    check(transpose_square(square))  # Same shape: validation cannot detect the axis swap.
    need(flat(square) != flat(transpose_square(square)), "shape-only negative missed")

    rejected((fixture[0], fixture[1], ((True,), *fixture[2][1:]), fixture[3]))
    rejected((fixture[0], fixture[1][:2], fixture[2], fixture[3]))
    rejected((((True, 0), (1, 9)), *fixture[1:]))
    print("mask/reset schedules:", count, "; permutation, hidden reset and axis swap witnesses passed")


if __name__ == "__main__":
    main()
