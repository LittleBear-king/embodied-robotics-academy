import sqlite3

ROWS = (
    # name, cold peak, steady peak, high peak, steady outcomes, retained at entry/end
    ("A", 105, 75, 80, "00001", 4, 4),
    ("B", 95, 75, 80, "00011", 4, 4),
    ("C", 95, 75, 80, "00001", 4, 7),
    ("D", 100, 75, 80, "00001", 4, 4),
    ("E", 95, 75, None, "00001", 4, 4),
    ("F", 105, 75, None, "00001", 4, 4),
)

SQL = """
WITH counts AS (
 SELECT f.*, COUNT(e.late) AS n, SUM(e.late) AS k
 FROM fixture f LEFT JOIN events e USING (name) GROUP BY f.name
), classified AS (
 SELECT name, n, k,
   CASE WHEN cold>100 OR steady>100 OR high>100 THEN 'FAIL'
        WHEN cold IS NULL OR steady IS NULL OR high IS NULL THEN 'UNKNOWN'
        ELSE 'PASS' END AS capacity,
   CASE WHEN n=0 THEN 'UNKNOWN' WHEN k*5>n THEN 'FAIL'
        ELSE 'PASS' END AS tail,
   CASE WHEN entering IS NULL OR ending IS NULL THEN 'UNKNOWN'
        WHEN ending>entering THEN 'FAIL' ELSE 'PASS' END AS stability
 FROM counts
)
SELECT name, capacity, tail, stability,
 CASE WHEN 'FAIL' IN (capacity,tail,stability) THEN 'REJECT'
      WHEN 'UNKNOWN' IN (capacity,tail,stability) THEN 'HOLD'
      ELSE 'PASS_FIXTURE_ONLY' END
FROM classified ORDER BY name
"""


def main():
    with sqlite3.connect(":memory:") as db:
        db.execute("""CREATE TABLE fixture(name PRIMARY KEY,
                   cold, steady, high, entering, ending)""")
        db.execute("CREATE TABLE events(name, late CHECK(late IN (0,1)))")
        for who, cold, steady, high, outcomes, entering, ending in ROWS:
            db.execute("INSERT INTO fixture VALUES (?,?,?,?,?,?)",
                       (who, cold, steady, high, entering, ending))
            db.executemany("INSERT INTO events VALUES (?,?)",
                           [(who, int(flag)) for flag in outcomes])
        db.execute("INSERT INTO fixture VALUES ('G',95,75,80,4,4)")
        rows = db.execute(SQL).fetchall()
    expected = [
        ("A", "FAIL", "PASS", "PASS", "REJECT"),
        ("B", "PASS", "FAIL", "PASS", "REJECT"),
        ("C", "PASS", "PASS", "FAIL", "REJECT"),
        ("D", "PASS", "PASS", "PASS", "PASS_FIXTURE_ONLY"),
        ("E", "UNKNOWN", "PASS", "PASS", "HOLD"),
        ("F", "FAIL", "PASS", "PASS", "REJECT"),
        ("G", "PASS", "UNKNOWN", "PASS", "HOLD"),
    ]
    if rows != expected:
        raise RuntimeError(f"unexpected gate matrix: {rows}")
    print("name capacity tail stability verdict")
    for row in rows:
        print(" ".join(row))
    print("actual SQLite; synthetic ledgers, no target-board qualification")


if __name__ == "__main__":
    main()
