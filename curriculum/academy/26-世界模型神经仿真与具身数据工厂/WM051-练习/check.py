"""Fictional school art-card permissions. No people, media or services."""
from collections import namedtuple
from itertools import combinations, product

Grant = namedtuple("Grant", "purpose collection desk fields begin end")
Request = namedtuple("Request", "purpose collection desk fields tick")
GRANTS = (
    Grant("catalog", "origami", "reading", frozenset(("shape", "tone")), 0, 4),
    Grant("catalog", "origami", "reading", frozenset(("box",)), 0, 4),
    Grant("exercise", "origami", "classroom", frozenset(("shape",)), 2, 6),
    Grant("catalog", "print", "reading", frozenset(("shape", "tone", "box")), 2, 5),
)
NEED = {"catalog": frozenset(("shape", "tone")), "exercise": frozenset(("shape",))}
FIELD = ("shape", "tone", "box")
TICKS = tuple(range(-1, 8))


def demand(condition, note):
    if not condition:
        raise ValueError(note)


def one_witness(q, grants):
    if NEED.get(q.purpose) != q.fields:
        return False
    return any(
        g.purpose == q.purpose and g.collection == q.collection and g.desk == q.desk
        and g.begin <= q.tick < g.end and q.fields <= g.fields
        for g in grants
    )


def snapshots(grants, candidates, ticks):
    """Materialize independent per-tick authorized rows, not a combined super-grant."""
    index = set()
    for g in grants:
        for fs in candidates:
            if NEED.get(g.purpose) == fs and not (fs-g.fields):
                for t in range(g.begin, g.end):
                    if t in ticks:
                        index.add(Request(g.purpose, g.collection, g.desk, fs, t))
    return index


def main():
    fields = tuple(frozenset(s) for n in range(4) for s in combinations(FIELD,n))
    allowed = snapshots(GRANTS, fields, TICKS)
    total = 0
    for p, c, desk, fs, t in product(
        ("catalog", "exercise", "unknown"), ("origami", "print", "unknown"),
        ("reading", "classroom", "unknown"), fields, TICKS,
    ):
        q = Request(p, c, desk, fs, t)
        demand(one_witness(q, GRANTS) == (q in allowed), "snapshot versus witness")
        total += 1

    base = Request("catalog", "origami", "reading", NEED["catalog"], 3)
    demand(one_witness(base, GRANTS), "positive")
    demand(not one_witness(base._replace(tick=4), GRANTS), "excluded endpoint")
    demand(not one_witness(base._replace(fields=frozenset(FIELD)), GRANTS), "unneeded field")
    demand(not one_witness(base._replace(desk="classroom"), GRANTS), "wrong desk")
    demand(not one_witness(base._replace(purpose="exercise", fields=NEED["exercise"]), GRANTS), "other purpose")
    split = (GRANTS[0]._replace(fields=frozenset(("shape",))),
             GRANTS[0]._replace(fields=frozenset(("tone",))))
    demand(not one_witness(base, split) and base not in snapshots(split, fields, TICKS), "don't union witnesses")
    print("catalog & exercise coverage grid:", total, "allowed:", len(allowed))
    print("one valid request and five deliberate denials")


if __name__ == "__main__":
    main()
