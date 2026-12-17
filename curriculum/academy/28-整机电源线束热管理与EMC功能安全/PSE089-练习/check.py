"""Comparison of invented paper tag records. No physical objects."""
from collections import Counter, defaultdict
from itertools import product

BASE = {"A": ("x", 2), "B": ("y", 2), "C": ("y", 3)}

def audit(plan, rows):
    groups = defaultdict(list)
    for key, mark, rev in rows:
        groups[key].append((mark, rev))
    answer = {}
    for key, expected in sorted(plan.items()):
        group = groups[key]
        answer[key] = ("missing" if not group else "duplicate" if len(group) > 1
                       else "revision" if group[0][1] != expected[1]
                       else "mark" if group[0][0] != expected[0] else "match")
    return tuple(answer.items()), tuple(sorted(groups.keys() - plan.keys()))

def reference(plan, rows):
    domain = set(plan)
    counts = Counter(row[0] for row in rows)
    seen = set(counts)
    uniques = {key for key in seen & domain if counts[key] == 1}
    at_revision = {key for key, _, rev in rows if key in uniques and plan[key][1] == rev}
    match = {key for key, mark, _ in rows if key in at_revision and plan[key][0] == mark}
    partitions = [("missing", domain - seen), ("duplicate", (domain & seen) - uniques),
                  ("revision", uniques - at_revision), ("mark", at_revision - match), ("match", match)]
    return tuple(sorted((key, label) for label, keys in partitions for key in keys)), tuple(sorted(seen - domain))

def require(value, msg):
    if not value:
        raise RuntimeError(msg)

def main():
    domain = tuple(product("ABCD", "xy", (2, 3)))
    n = 0
    for length in range(5):
        for rows in product(domain, repeat=length):
            actual = audit(BASE, rows)
            require(actual == reference(BASE, rows), "independent partition")
            require(actual == audit(BASE, rows[::-1]), "order independence")
            n += 1
    require(audit(BASE, (("A","x",2),("B","x",2),("C","y",2),("D","x",2))) ==
            ((("A","match"),("B","mark"),("C","revision")),("D",)), "mixed fixture")
    require(audit(BASE, (("A","x",2),("A","x",2)))[0][0] == ("A","duplicate"), "same text duplicate")
    require(audit(BASE, (("A","y",3),))[0][0] == ("A","revision"), "revision first")
    require(audit(BASE, (("B","y",2),("C","y",3)))[0][1:] ==
            (("B","match"),("C","match")), "same glyph different IDs")
    require(audit({}, (("B","y",2),)) == ((),("B",)), "empty baseline")
    print("invented paper ledgers compared:", n)
    print("mixed, repeated-as-equal, precedence, shared glyph and empty controls: pass")
if __name__ == "__main__":
    main()
