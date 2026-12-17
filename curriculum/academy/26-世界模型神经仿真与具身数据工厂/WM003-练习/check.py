"""Exact offline audit of invented reading cards."""
import hashlib
from collections import Counter
from itertools import product

IDS = ("A", "B", "C")
ALLOWED = frozenset(IDS)
FAMILIES = {"A": "red", "B": "red", "C": "blue"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def report(plan, rows):
    queue = {}
    for key, data in rows:
        queue.setdefault(key, []).append(data)
    extra = tuple(sorted(set(queue) - plan.keys()))
    missing, duplicate, mismatch, accepted = [], [], [], []
    for key, expected in sorted(plan.items()):
        actual = queue.get(key, ())
        if len(actual) == 0:
            missing.append(key)
        elif len(actual) != 1:
            duplicate.append(key)
        elif digest(actual[0]) != expected:
            mismatch.append(key)
        else:
            accepted.append(key)
    return tuple(map(tuple, (missing, duplicate, mismatch, accepted))) + (extra,)


def independent(plan, rows):
    counts = Counter(key for key, _ in rows)
    present = frozenset(counts)
    expected = frozenset(plan)
    singles = {key for key in expected & present if counts[key] == 1}
    good = {key for key, data in rows if key in singles and
            hashlib.new("sha256", memoryview(data)).hexdigest() == plan[key]}
    return tuple(map(lambda x: tuple(sorted(x)),
                     (expected - present, (expected & present) - singles,
                      singles - good, good, present - expected)))


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def fixed():
    require(digest(b"abc") ==
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            "fixed digest vector")
    plan = {"A": digest(b"abc"), "B": digest(b"abc"), "C": digest(b"abc")}
    rows = (("B", b"abc"), ("B", b"abc"), ("C", b"abc\n"), ("D", b"abc"))
    wanted = (("A",), ("B",), ("C",), (), ("D",))
    require(report(plan, rows) == independent(plan, rows) == wanted, "mixed fixture")
    require(report({"A": digest(b"")}, (("A", b""),))[3] == ("A",), "empty accepted bytes")
    require(report({"A": digest(b"")}, ())[0] == ("A",), "absent not empty")
    require(report({"A": digest(b"abc"), "B": digest(b"abc")},
                   (("A", b"abc"), ("B", b"abc")))[3] == ("A", "B"),
            "equal bytes not duplicate ID")
    require(report({"A": digest(b"abc")}, (("A", b"abc"), ("A", b"bad")))[1] == ("A",),
            "do not hide duplicate by choosing valid copy")


def main():
    fixed()
    samples = tuple(product((*IDS, "D"), (b"", b"abc", b"abc\n")))
    n = 0
    for mask in range(8):
        plan = {key: digest(b"abc") for i, key in enumerate(IDS) if mask & (1 << i)}
        for length in range(4):
            for rows in product(samples, repeat=length):
                result = report(plan, rows)
                require(result == independent(plan, rows), "differential mismatch")
                require(result == report(plan, tuple(reversed(rows))), "row order")
                require(sum(map(len, result[:4])) == len(plan), "partition")
                n += 1
    print("invented inventories compared:", n)
    print("fixed vector, empty vs missing, duplicate and extra controls: pass")


if __name__ == "__main__":
    main()
