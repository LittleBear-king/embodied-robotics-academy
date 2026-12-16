"""Fictional classroom capability contracts; no external input or I/O."""
import itertools
import json
import sqlite3

TASKS = (
    ("marker", "observe", "curator", "west", "a"),
    ("ruling", "decide", "editor", "west", "a"),
    ("receipt", "record", "archivist", "west", "a"),
)
GRANTS = (
    ("observe", "curator", "west", "a"),
    ("decide", "editor", "west", "a"),
    ("record", "archivist", "west", "a"),
)


def direct(tasks, grants):
    index = set(grants)
    return sorted(name for name, *claim in tasks if tuple(claim) not in index)


def relational(tasks, grants):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE need (name, verb, person, scope, epoch)")
        db.execute("CREATE TABLE grant_ (verb, person, scope, epoch)")
        db.executemany("INSERT INTO need VALUES (?,?,?,?,?)", tasks)
        db.executemany("INSERT INTO grant_ VALUES (?,?,?,?)", grants)
        return [r[0] for r in db.execute("""
            SELECT n.name FROM need n
            WHERE NOT EXISTS (SELECT 1 FROM grant_ g
                WHERE (n.verb,n.person,n.scope,n.epoch)
                    = (g.verb,g.person,g.scope,g.epoch))
            ORDER BY n.name
        """)]


def main():
    cases = [
        ("complete", GRANTS, []),
        ("missing", GRANTS[:1] + GRANTS[2:], ["ruling"]),
        ("wrong_actor", GRANTS[:1] + (("decide", "curator", "west", "a"),) + GRANTS[2:], ["ruling"]),
        ("wrong_scope", GRANTS[:1] + (("decide", "editor", "east", "a"),) + GRANTS[2:], ["ruling"]),
        ("wrong_epoch", GRANTS[:1] + (("decide", "editor", "west", "b"),) + GRANTS[2:], ["ruling"]),
        ("duplicate", GRANTS + GRANTS, []),
        ("empty", (), ["marker", "receipt", "ruling"]),
        ("conflicting_decoys", GRANTS[:1] + (
            ("decide", "editor", "east", "a"), ("decide", "editor", "west", "b"),
        ) + GRANTS[2:], ["ruling"]),
    ]
    reports = {}
    for name, grants, expected in cases:
        if direct(TASKS, grants) != expected or relational(TASKS, grants) != expected:
            raise RuntimeError(name)
        reports[name] = expected
    for included in itertools.product((False, True), repeat=len(GRANTS)):
        grants = tuple(g for g, keep in zip(GRANTS, included) if keep)
        if direct(TASKS, grants) != relational(TASKS, grants):
            raise RuntimeError("finite subset divergence")
    print(json.dumps({"cases": reports, "subsets": 8}, sort_keys=True))


if __name__ == "__main__":
    main()
