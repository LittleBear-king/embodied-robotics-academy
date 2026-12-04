import argparse
from fractions import Fraction
import json
from pathlib import Path

ARRIVAL = (0, 1, 2, 7, 13, 17, 18, 20)
BUDGET = 8
CUT = 22


def schedule(size, duration):
    if len(ARRIVAL) % size:
        raise ValueError("illustration requires complete batches")
    available = 0
    rows = []
    for n in range(0, len(ARRIVAL), size):
        group = ARRIVAL[n:n+size]
        start = max(available, group[-1])
        available = start + duration
        for t in group:
            rows.append([t, start, available])
    return rows


def statistics(rows, cut):
    latencies, pending = [], []
    ontime = late = unknown = 0
    for t, start, end in rows:
        if not t <= start <= end or t > cut:
            raise ValueError("invalid paper timing or audit window")
        if end <= cut:
            delay = end - t
            latencies.append(delay)
            if delay <= BUDGET:
                ontime += 1
            else:
                late += 1
        else:
            age = cut - t
            pending.append(age)
            if age >= BUDGET:
                late += 1
            else:
                unknown += 1
    count = len(latencies)
    return {"available": count, "latencies": latencies, "pending_ages": pending,
            "mean_complete": str(Fraction(sum(latencies), count)) if count else None,
            "completion_rate_per_tick": str(Fraction(count, cut)),
            "budget": [ontime, late, unknown]}


def report():
    value = {"arrival": list(ARRIVAL), "deadline": BUDGET, "audit_end": CUT, "policies": {}}
    for key, size, duration in (("serial", 1, 3), ("batch4", 4, 4)):
        rows = schedule(size, duration)
        total = max(row[2] for row in rows)
        busy = len(rows)//size*duration
        value["policies"][key] = {"rows": rows, "busy": busy, "per_item_busy": str(Fraction(busy, len(rows))),
                                  "drain_end": total, "full": statistics(rows, total),
                                  "at_22": statistics(rows, CUT)}
    return value


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", required=True, type=Path)
    args = cli.parse_args()
    value = report()
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(value, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
