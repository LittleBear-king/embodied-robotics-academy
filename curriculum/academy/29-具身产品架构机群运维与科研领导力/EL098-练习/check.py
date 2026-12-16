"""Paper-only report cross-reference check; no outside inputs."""
from collections import defaultdict
from itertools import product

NORMAL = ("locate", "ordinary", "A2", "alpha", "first")
CORRECT = ("amend", "corrected", "A2", "beta", "first")
REASON = ("explain", "corrected", "A2", "beta", "first")
NEW = ("locate", "ordinary", "B1", "alpha", "first")
QUERIES = (NORMAL, CORRECT, REASON, NEW)
ROWS = (
    (NORMAL, "+", "paper-1"),
    (NORMAL, "+", "copy-of-paper-1"),
    (CORRECT, "+", "summary-2"),
    (CORRECT, "-", "summary-3"),
    (REASON, "-", "paper-4"),
    (NEW, "+", "paper-5"),
    ((CORRECT[0], CORRECT[1], CORRECT[2], "gamma", CORRECT[4]), "+", "paper-6"),
    ((*REASON[:-1], "familiar"), "+", "paper-7"),
    (REASON, "+", None),  # an assertion in prose with no paper source
)


def equal(actual, expected, description):
    if actual != expected:
        raise ValueError(f"{description}: {actual!r} != {expected!r}")


def by_scan(rows, key):
    outcomes = {outcome for tag, outcome, source in rows if tag == key and source is not None}
    if len(outcomes) > 1:
        return "conflict"
    if outcomes == {"+"}:
        return "supports"
    if outcomes == {"-"}:
        return "counter"
    return "unknown"


def by_index(rows):
    signs = defaultdict(int)
    for key, sign, source in rows:
        if source:
            signs[key] |= {"+": 1, "-": 2}[sign]
    translate = ("unknown", "supports", "counter", "conflict")
    return tuple(translate[signs[key]] for key in QUERIES)


num = 0
for select in product((False, True), repeat=len(ROWS)):
    subset = tuple(row for row, include in zip(ROWS, select) if include)
    equal(tuple(by_scan(subset, key) for key in QUERIES), by_index(subset), "independent index")
    equal(by_index(tuple(reversed(subset))), by_index(subset), "record order")
    num += len(QUERIES)

equal(by_index(ROWS), ("supports", "conflict", "counter", "supports"), "fixed case")
equal(by_index(ROWS[4:]), ("unknown", "unknown", "counter", "supports"), "wrong identity not reused")
equal(by_index(ROWS[:2]), ("supports", "unknown", "unknown", "unknown"), "duplicated copy")
equal(by_index(ROWS[8:]), ("unknown",) * 4, "no paper source")
print(f"request comparisons: {num}")
print("fixed case:", ", ".join(by_index(ROWS)))
print("identity, order, copies and missing-source controls checked")
