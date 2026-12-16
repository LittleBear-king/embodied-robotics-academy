import json
import sqlite3
from fractions import Fraction as F
from math import ceil


def audit(ok, message):
    if not ok:
        raise RuntimeError(message)


lots = {
    "A": (60, 4, 6, 2, 400, 97),
    "B": (48, 8, 24, 6, 1100, 91),
}
rows = []
flow = {}
for tag, (controller, incoming_reject, rework, unrecovered, maintenance, available) in lots.items():
    purchased = 100
    entered = purchased - incoming_reject
    good = entered - unrecovered
    audit(0 <= unrecovered <= rework <= entered, "FLOW")
    flow[tag] = {"purchased": purchased, "entered": entered, "reworked": rework, "good": good,
                 "availability_ticks_per_100": available}
    rows += [(tag, "controller", purchased, controller), (tag, "material", purchased, 45),
             (tag, "freight", 1, 600), (tag, "assembly", entered, 15),
             (tag, "inspection", entered, 4), (tag, "rework", rework, 27),
             (tag, "maintenance", 1, maintenance)]

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE cost (lot TEXT, item TEXT, count INTEGER, rate INTEGER, PRIMARY KEY(lot,item))")
conn.executemany("INSERT INTO cost VALUES (?, ?, ?, ?)", rows)
sql = dict(conn.execute("SELECT lot, SUM(count * rate) FROM cost GROUP BY lot ORDER BY lot"))
audit(sql == {"A": 13486, "B": 13396}, "PAPER_TOTALS")
audit(sql == {lot: sum(n*r for t, _, n, r in rows if t == lot) for lot in lots}, "PY_SQL")
audit([flow[x]["good"] for x in ("A", "B")] == [94, 86], "PAPER_FLOW")
denom = {x: F(sql[x], flow[x]["good"]) for x in sorted(lots)}
audit(denom["A"] < denom["B"] and sql["A"] > sql["B"] and lots["A"][0] > lots["B"][0], "RANK_REVERSAL")
b_required = ceil(F(sql["B"], 1) / denom["A"])
b_other = sql["B"] - 100 * lots["B"][0]
b_rate = (86 * denom["A"] - b_other) / 100
audit(b_required == 94 and b_required > flow["B"]["entered"], "FIXED_OTHER_ASSUMPTIONS")
audit(b_rate == F(87943, 2350), "PAPER_THRESHOLD")
print(json.dumps({"flow": flow, "cost_total": sql,
                  "cost_per_good": {k: str(v) for k, v in denom.items()},
                  "B_fixed_assumptions_equal_controller_rate": str(b_rate),
                  "B_fixed_spend_required_good_units": b_required,
                  "not_actual_quote": True}, sort_keys=True))
