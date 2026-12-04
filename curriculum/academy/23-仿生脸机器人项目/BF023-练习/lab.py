"""Paper-only scheduler and observation ledger; does not open any interface."""
import argparse
import csv
from collections import Counter
from pathlib import Path

NODES = ("A", "B", "C")
MODES = {
    "early-normal": ("ABC", 4, False),
    "early-slow": ("ABC", 9, False),
    "late-slow": ("ACB", 9, False),
    "early-miss": ("ABC", 9, True),
}
LIMIT = 8


def replay(order, length_b, hide_b):
    if sorted(order) != list(NODES):
        raise ValueError("roster")
    # Group-write bookkeeping reserves [0,3); no observations are supplied.
    cursor = 3
    results = {}
    for n in order:
        width = length_b if n == "B" else 4
        end = cursor + width
        sample = cursor + 1
        results[n] = (cursor, end, None if n == "B" and hide_b else sample,
                      None if n == "B" and hide_b else end)
        cursor = end
    return cursor, results


def audit(mode, order, length_b, hide_b):
    release, observations = replay(order, length_b, hide_b)
    for horizon in (12, 16, 20):
        for n in NODES:
            begin, end, sample, adopt = observations[n]
            if sample is None:
                state, age, resident = "missing", None, None
            elif horizon < adopt:
                state, age, resident = "not-visible", None, None
            else:
                age, resident = horizon-sample, horizon-adopt
                state = "fresh" if age <= LIMIT else "stale"
            yield (mode, horizon, n, begin, end, sample, adopt, release, state, age, resident)


def build():
    rows = [r for mode, args in MODES.items() for r in audit(mode, *args)]
    hist = Counter((r[0], r[2], r[8], r[9]) for r in rows)
    return rows, [(mode,n,state,age,count) for (mode,n,state,age), count in sorted(hist.items())]


def export(directory):
    directory.mkdir(exist_ok=False)
    rows, hist = build()
    for name, header, values in (
        ("phases.csv", ("case","horizon","channel","start","end","sample","adopt","release","state","age","resident"), rows),
        ("histogram.csv", ("case","channel","state","age","count"), hist),
    ):
        with (directory / name).open("x", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(values)
    lines = ["One mark per consumption horizon; blank age is not zero."]
    for mode, n, state, age, count in hist:
        shown = "?" if age is None else str(age)
        lines.append(f"{mode:13} {n} {state:11} {shown:>2} {'#' * count}")
    (directory / "histogram.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir",type=Path)
    args = parser.parse_args()
    if args.new_dir:
        export(args.new_dir)
    print("BF023: four fictional modes, three horizons, 36 planned rows; no devices.")
