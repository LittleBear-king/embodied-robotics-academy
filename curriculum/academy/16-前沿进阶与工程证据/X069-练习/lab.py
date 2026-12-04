import argparse
from fractions import Fraction
import json
from pathlib import Path

LENGTHS = (1,2,1,2)
RATE, INITIAL = 3, 2
PAPER = {
    "safe": (0, (2,4,1,3)),
    "early_recovers": (0, (6,2,2,2)),
    "exact_end": (0, (1,3,3,5)),
    "late_exceeds": (0, (2,3,3,6)),
    "carry_debit": (3, (1,1,1,1)),
    "missing_middle": (0, None),
}


def summarize(start, rates):
    if rates is None:
        return {"ledger": None, "lowest_slack": None, "violation_infimum": None,
                "initially_violating": None, "violation_duration": None,
                "prefix": "unknown", "endpoint": "unknown"}
    cells = []
    t, spent = 0, start
    slack = INITIAL - spent
    cells.append([t, spent, INITIAL + RATE*t, slack])
    violation_starts, length = [], Fraction(0)
    for delta, rate in zip(LENGTHS, rates):
        step = RATE-rate
        next_slack = slack + step*delta
        if slack < 0:
            violation_starts.append(Fraction(t))
            length += Fraction(-slack, step) if next_slack > 0 else delta
        elif next_slack < 0:
            cross = Fraction(slack, -step)
            violation_starts.append(t + cross)
            length += delta-cross
        t += delta
        spent += delta*rate
        slack = next_slack
        cells.append([t, spent, INITIAL + RATE*t, slack])
    return {"ledger": cells, "lowest_slack": min(row[3] for row in cells),
            "violation_infimum": str(min(violation_starts)) if violation_starts else None,
            "initially_violating": cells[0][3] < 0, "violation_duration": str(length),
            "prefix": "miss" if violation_starts else "pass",
            "endpoint": "pass" if slack >= 0 else "miss"}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    result = {"window": 6, "allowance": [INITIAL, RATE],
              "cases": {key: summarize(*row) for key, row in PAPER.items()}}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(result, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
