import json
import sqlite3


def must(ok, code):
    if not ok:
        raise RuntimeError(code)


frames = [("F7", 100, "e2"), ("F8", 160, "e2"), ("F6", 100, "e1")]
trace = [("old", "F7", 260, "duck-review"), ("new", "F8", 210, "duck-review"),
         ("prev", "F6", 210, "duck-review")]
results = [("01", "new", "F8", 220, "duck-review", 17),
           ("02", "old", "F8", 295, "duck-review", 17),
           ("03", "old", "F7", 295, "duck-review", 17),
           ("04", "new", "F8", 220, "face-review", 17),
           ("05", "missing", "F8", 222, "duck-review", 17),
           ("06", "new", "F8", 205, "duck-review", 17),
           ("07", "prev", "F6", 220, "duck-review", 17)]
con = sqlite3.connect(":memory:")
con.executescript("""
CREATE TABLE f (id TEXT PRIMARY KEY, captured INTEGER, epoch TEXT);
CREATE TABLE t (id TEXT PRIMARY KEY, used TEXT, completed INTEGER, intended TEXT);
CREATE TABLE r (id TEXT PRIMARY KEY, trace TEXT, claimed TEXT, received INTEGER, target TEXT, payload INTEGER);
""")
con.executemany("INSERT INTO f VALUES (?, ?, ?)", frames)
con.executemany("INSERT INTO t VALUES (?, ?, ?, ?)", trace)
con.executemany("INSERT INTO r VALUES (?, ?, ?, ?, ?, ?)", results)
sql = con.execute("""
SELECT r.id, t.used, t.completed, r.received, r.target,
       CASE WHEN t.id IS NULL OR f.id IS NULL THEN 'UNKNOWN_SOURCE'
            WHEN f.epoch != 'e2' THEN 'UNKNOWN_EPOCH'
            WHEN r.claimed != t.used THEN 'SOURCE_MISMATCH'
            WHEN t.intended != r.target THEN 'TARGET_MISMATCH'
            WHEN t.completed < f.captured OR r.received < t.completed THEN 'ORDER_CONFLICT'
            WHEN r.received - f.captured > 150 THEN 'STALE'
            ELSE 'OFFLINE_REVIEW_ROW' END,
       CASE WHEN f.epoch = 'e2' AND t.completed >= f.captured AND r.received >= t.completed
            THEN r.received - f.captured ELSE NULL END
  FROM r LEFT JOIN t ON r.trace = t.id LEFT JOIN f ON t.used = f.id
 ORDER BY r.id
""").fetchall()
manual = [
    ("01", "F8", 210, 220, "duck-review", "OFFLINE_REVIEW_ROW", 60),
    ("02", "F7", 260, 295, "duck-review", "SOURCE_MISMATCH", 195),
    ("03", "F7", 260, 295, "duck-review", "STALE", 195),
    ("04", "F8", 210, 220, "face-review", "TARGET_MISMATCH", 60),
    ("05", None, None, 222, "duck-review", "UNKNOWN_SOURCE", None),
    ("06", "F8", 210, 205, "duck-review", "ORDER_CONFLICT", None),
    ("07", "F6", 210, 220, "duck-review", "UNKNOWN_EPOCH", None),
]
must(sql == manual, "HAND_LEDGER")
must(295 - 160 <= 150 < sql[1][-1], "PLAUSIBLE_BUT_WRONG_CLAIMED_AGE")
must(len(set(row[-1] for row in results)) == 1, "PAYLOAD_VALUE_CANNOT_PROVE_PROVENANCE")
print(json.dumps({"rows": sql, "claimed_age_in_counterexample": 135,
                  "scope": "synthetic records, no model/service/consumer"}, sort_keys=True))
