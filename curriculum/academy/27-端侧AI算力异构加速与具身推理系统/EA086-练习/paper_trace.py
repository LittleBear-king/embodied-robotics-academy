from itertools import product

ANCHOR = ("paper-trace-1", "rule-v1", "book-A", 2)
OTHER = ("paper-trace-1", "rule-v2", "book-A", 2)
INPUTS = (("A", "ADD", 2), ("B", "ADD", -1), ("C", "CUT", 0),
          ("D", "ADD", 3), ("E", "ADD", -3))


def validate(anchor, inputs):
    form, rule, book, initial = anchor
    if (form != "paper-trace-1" or rule not in ("rule-v1", "rule-v2")
            or not book or type(initial) is not int):
        raise ValueError("unknown paper anchor")
    used = set()
    for ident, op, value in inputs:
        if (not ident or ident in used or op not in ("ADD", "CUT") or
                type(value) is not int or not -3 <= value <= 3 or (op == "CUT" and value != 0)):
            raise ValueError("bad paper input")
        used.add(ident)


def replay(anchor, inputs):
    validate(anchor, inputs)
    sign = 1 if anchor[1] == "rule-v1" else -1
    state = anchor[3]
    out = []
    for i, (ident, op, value) in enumerate(inputs):
        before = state
        state = state + sign * value if op == "ADD" else 0
        out.append((i, ident, op, value, before, state))
    return tuple(out)


def reference(anchor, inputs):
    def score(prefix):
        cuts = [i for i, (_, op, _) in enumerate(prefix) if op == "CUT"]
        start = cuts[-1] + 1 if cuts else 0
        total = sum(value for _, _, value in prefix[start:])
        return (0 if cuts else anchor[3]) + (total if anchor[1] == "rule-v1" else -total)

    return tuple((i, *row, score(inputs[:i]), score(inputs[:i + 1]))
                 for i, row in enumerate(inputs))


def compare(expected_anchor, expected_inputs, reference_trace,
            claimed_anchor, claimed_inputs, reported_trace):
    if expected_anchor != claimed_anchor:
        return "anchor_mismatch", None
    if expected_inputs != claimed_inputs:
        return "input_mismatch", None
    if len(reference_trace) != len(reported_trace):
        return "trace_length", None
    for i, (a, b) in enumerate(zip(reference_trace, reported_trace)):
        if a != b:
            return "trace_mismatch", i
    return "match", None


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


base = replay(ANCHOR, INPUTS)
other = replay(OTHER, INPUTS)
require(tuple(row[-1] for row in base), (4, 3, 0, 3, 0), "hand v1 scores")
require(tuple(row[-1] for row in other), (0, 1, 0, -3, 0), "hand v2 scores")
require(base, reference(ANCHOR, INPUTS), "fixture oracle")
require(other, reference(OTHER, INPUTS), "alternate fixture oracle")
bad_row = (*base[1][:-1], 6)
altered = (base[0], bad_row, *base[2:])
swapped = (INPUTS[1], INPUTS[0], *INPUTS[2:])
observations = [
    ("intact", ANCHOR, INPUTS, base, ("match", None)),
    ("changed_rule", OTHER, INPUTS, other, ("anchor_mismatch", None)),
    ("changed_book", ("paper-trace-1", "rule-v1", "book-B", 2),
     INPUTS, base, ("anchor_mismatch", None)),
    ("reordered", ANCHOR, swapped, replay(ANCHOR, swapped), ("input_mismatch", None)),
    ("short_trace", ANCHOR, INPUTS, base[:-1], ("trace_length", None)),
    ("changed_step", ANCHOR, INPUTS, altered, ("trace_mismatch", 1)),
]
for label, anchor, inputs, rows, wanted in observations:
    observed = compare(ANCHOR, INPUTS, base, anchor, inputs, rows)
    require(observed, wanted, label)
    print(label, observed[0], "-" if observed[1] is None else observed[1])

matrix = 0
ops = (("ADD", 1), ("ADD", -1), ("ADD", 0), ("CUT", 0))
for length, seed, rule in product(range(5), (-1, 0, 2), ("rule-v1", "rule-v2")):
    anchor = ("paper-trace-1", rule, "synthetic", seed)
    for tokens in product(ops, repeat=length):
        input_word = tuple((str(i), *entry) for i, entry in enumerate(tokens))
        require(replay(anchor, input_word), reference(anchor, input_word), "prefix oracle")
        matrix += 1

bad = [
    (("other", "rule-v1", "book-A", 2), INPUTS),
    (("paper-trace-1", "unknown", "book-A", 2), INPUTS),
    (("paper-trace-1", "rule-v1", "book-A", True), INPUTS),
    (ANCHOR, (("A", "ADD", 2), ("A", "ADD", 1))),
    (ANCHOR, (("A", "CUT", 2),)),
    (ANCHOR, (("A", "ADD", 4),)),
]
for anchor, inputs in bad:
    try:
        replay(anchor, inputs)
    except ValueError:
        continue
    raise RuntimeError("invalid paper record accepted")

print(f"end_v1={base[-1][-1]} end_v2={other[-1][-1]} matrix={matrix} invalid={len(bad)}")
