from itertools import permutations
import sqlite3

# Identity, source step, generation, schema, confidence class, score, start, end.
BASE = (
    ("req-A", 18, 3, 2, "cal-v1", 900, 18, 23),
    ("req-B", 18, 4, 2, "cal-v1", 700, 18, 23),
    ("req-C", 16, 9, 2, "cal-v1", 999, 18, 23),
    ("wrong-schema", 19, 99, 1, "cal-v1", 999, 18, 23),
    ("wrong-confidence", 19, 99, 2, "other", 999, 18, 23),
)
SQL = """
SELECT id FROM candidates
WHERE start<=:target AND :target<end
  AND schema=2 AND domain='cal-v1'
  AND score BETWEEN 0 AND 1000
  AND :now-source BETWEEN 0 AND 5
ORDER BY :now-source ASC, generation DESC, score DESC, id COLLATE BINARY ASC
LIMIT 1
"""


def choose(db, rows, target=21):
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError("duplicate identity outside fixture contract")
    db.execute("DELETE FROM candidates")
    db.executemany("INSERT INTO candidates VALUES (?,?,?,?,?,?,?,?)", rows)
    result = db.execute(SQL, {"target": target, "now": 20}).fetchone()
    return result[0] if result else None


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def main():
    with sqlite3.connect(":memory:") as db:
        db.execute("""CREATE TABLE candidates(id PRIMARY KEY, source, generation,
                   schema, domain, score, start, end)""")
        count = 0
        for case in permutations(BASE):
            need(choose(db, case) == "req-B", "generation and order")
            count += 1
        age = ("req-younger", 19, 1, 2, "cal-v1", 100, 18, 23)
        confidence = ("req-higher", 18, 4, 2, "cal-v1", 800, 18, 23)
        tie = ("req-0", 18, 4, 2, "cal-v1", 700, 18, 23)
        for pair, winner in [((BASE[1], age), "req-younger"),
                             ((BASE[1], confidence), "req-higher"),
                             ((BASE[1], tie), "req-0")]:
            for case in permutations(pair):
                need(choose(db, case) == winner, "rank component")
        need(choose(db, BASE, target=23) is None, "right endpoint")
        try:
            choose(db, (BASE[1], BASE[1]))
        except ValueError:
            pass
        else:
            raise RuntimeError("duplicate not rejected")
        print(f"target=21 selected=req-B in {count} insertion orders")
        print("rank controls: younger=req-younger higher-score=req-higher tie=req-0")
        print("target=23 no choice; duplicate fixture identity rejected")
    print("actual SQLite ordering; synthetic candidates, no actuation")


if __name__ == "__main__":
    main()
