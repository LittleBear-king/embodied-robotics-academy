import sqlite3


def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def main():
    # Authored events only. Time is integer seconds; latency is integer ms.
    fixture = (
        ("short", 0, 55, 6, 1800, 0, "reference"),
        ("short", 1, 55, 6, 1800, 0, "reference"),
        ("cool_slow", 10, 55, 13, 1800, 0, "competing"),
        ("cool_slow", 11, 55, 15, 1800, 0, "competing"),
        ("cool_slow", 12, 56, 14, 1800, 0, "competing"),
        ("hot_fast", 10, 75, 6, 1800, 0, "reference"),
        ("hot_fast", 11, 76, 7, 1800, 0, "reference"),
        ("hot_fast", 12, 75, 6, 1800, 0, "reference"),
        ("flag_and_drop", 10, 75, 14, 1200, 1, "reference"),
        ("flag_and_drop", 11, 76, 15, 1200, 1, "reference"),
        ("flag_and_drop", 12, 76, 16, 1200, 1, "reference"),
        ("missing", 10, 75, 15, None, None, "reference"),
        ("missing", 11, 76, 14, None, None, "reference"),
        ("missing", 12, 76, 16, None, None, "reference"),
        ("missing", 13, 75, 1, 1800, 0, "reference"),  # right endpoint excluded
    )
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE events (run, tick, temp, latency, mhz, flag, load)")
        db.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)", fixture)
        sql = """SELECT COUNT(*), MIN(temp), MAX(temp), SUM(latency),
                        COUNT(CASE WHEN latency > 10 THEN 1 END),
                        MIN(mhz), MAX(mhz), COUNT(mhz),
                        COUNT(CASE WHEN flag = 1 THEN 1 END), COUNT(flag)
                 FROM events WHERE run=? AND tick>=? AND tick<?"""
        summaries = {}
        for run in ["short", "cool_slow", "hot_fast", "flag_and_drop", "missing"]:
            lo, hi = (0, 2) if run == "short" else (10, 13)
            summaries[run] = db.execute(sql, (run, lo, hi)).fetchone()
        need(summaries == {
            "short": (2, 55, 55, 12, 0, 1800, 1800, 2, 0, 2),
            "cool_slow": (3, 55, 56, 42, 3, 1800, 1800, 3, 0, 3),
            "hot_fast": (3, 75, 76, 19, 0, 1800, 1800, 3, 0, 3),
            "flag_and_drop": (3, 75, 76, 45, 3, 1200, 1200, 3, 3, 3),
            "missing": (3, 75, 76, 45, 3, None, None, 0, 0, 0),
        }, "window and aggregation witness")
        def label(row):
            n, _, _, _, _, flo, fhi, fn, asserted, flagn = row
            if fn != n or flagn != n:
                return "indeterminate"
            if asserted == n and fhi < 1800:  # not a sufficient causal test
                return "co-observed-only"
            if asserted == 0 and flo == fhi == 1800:
                return "no-such-indication-in-fixture"
            return "indeterminate"
        need(label(summaries["flag_and_drop"]) == "co-observed-only", "scope")
        need(label(summaries["missing"]) == "indeterminate", "NULL isn't zero")
        for run, row in summaries.items():
            n, tlo, thi, total, misses, *_ = row
            print(f"{run}: events={n} temp={tlo}..{thi} sum_ms={total} "
                  f"late={misses}/{n} evidence={label(row)}")
    print("actual SQLite queries; all telemetry and times synthetic; no hardware diagnosis")


if __name__ == "__main__":
    main()
