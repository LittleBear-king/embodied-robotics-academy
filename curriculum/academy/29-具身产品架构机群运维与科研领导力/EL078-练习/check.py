FIXTURE = (("a", "X", 1), ("b", "X", 0), ("c", "Y", 1), ("d", "Y", 1))
EXPECTED = {"a": "X", "b": "X", "c": "Y", "d": "Y"}

def report(rows, *, positive=1, negative=0):
    ids = {i for i, _, _ in rows}
    if len(ids) != len(rows):
        return "duplicate", None
    if ids != EXPECTED.keys() or any(EXPECTED[i] != v for i, v, _ in rows):
        return "identity-open", None
    if positive != 1 or negative != 0:
        return "control-open", None
    if any(y not in (0, 1) for _, _, y in rows):
        return "outcome-open", None
    delta = sum(y for _, v, y in rows if v == "X") - sum(y for _, v, y in rows if v == "Y")
    return ("target-met" if delta >= 1 else "target-missed"), delta

CASES = [
    (FIXTURE, {}, ("target-missed", -1)),
    (FIXTURE, {"positive": 0}, ("control-open", None)),
    (FIXTURE, {"negative": 1}, ("control-open", None)),
    (FIXTURE[:-1], {}, ("identity-open", None)),
    (FIXTURE[:3] + (("c", "Y", 1),), {}, ("duplicate", None)),
    (FIXTURE[:3] + (("d", "X", 1),), {}, ("identity-open", None)),
    (FIXTURE[:3] + (("d", "Y", None),), {}, ("outcome-open", None)),
    ((("a", "X", 1), ("b", "X", 1), ("c", "Y", 1), ("d", "Y", 0)),
     {}, ("target-met", 1)),
    (tuple(reversed(FIXTURE)), {}, ("target-missed", -1)),
]
for idx, (rows, kw, expected) in enumerate(CASES, 1):
    actual = report(rows, **kw)
    if actual != expected:
        raise RuntimeError((idx, actual, expected))
    print(idx, actual)
