"""Toy integer ticks only; no messages, ports, network, or hardware."""
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Slot:
    node: str
    outbound: int
    turn: int
    inbound: int
    deadline: int
    guard: int
    start_rx: int | None
    valid: bool = True


NORMAL = (
    Slot("chalk-A", 3, 2, 4, 10, 1, 2),
    Slot("chalk-B", 4, 2, 5, 11, 2, 3),
    Slot("chalk-C", 3, 1, 3, 8, 1, 1),
)
SCENES = {
    "nominal": NORMAL,
    "silent": (NORMAL[0], Slot("chalk-B", 4, 2, 5, 11, 2, None), NORMAL[2]),
    "late": (NORMAL[0], Slot("chalk-B", 4, 2, 5, 11, 2, 7), NORMAL[2]),
    "bad": (NORMAL[0], Slot("chalk-B", 4, 2, 5, 11, 2, 3, False), NORMAL[2]),
    "boundary": (NORMAL[0], Slot("chalk-B", 4, 2, 5, 11, 2, 6), NORMAL[2]),
}


def run(slots):
    now = 0
    result = []
    for s in slots:
        if not (s.outbound > 0 and s.inbound > 0 and 0 <= s.turn <= s.deadline and s.guard >= 0):
            raise ValueError("invalid duration")
        if s.start_rx is not None and s.start_rx < 0:
            raise ValueError("negative offset")
        tx_end = now + s.outbound
        listen = tx_end + s.turn
        cutoff = tx_end + s.deadline
        first = None if s.start_rx is None else tx_end + s.start_rx
        last = None if first is None else first + s.inbound
        if first is None:
            state = "silent"
        elif first < listen:
            state = "too-early"
        elif last > cutoff:
            state = "late"
        elif not s.valid:
            state = "invalid"
        else:
            state = "ok"
        terminal = last if state == "ok" else cutoff
        release = terminal + s.guard
        result.append((s.node, now, tx_end, listen, cutoff, first, last, state, terminal, release,
                       last if state == "ok" else None))
        now = release
    return result


def export(path):
    with path.open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("scene","node","start","tx_end","listen","cutoff","first","last",
                         "outcome","terminal","release","adopted"))
        for scene, slots in SCENES.items():
            writer.writerows((scene, *r) for r in run(slots))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-csv", type=Path)
    args = parser.parse_args()
    if args.new_csv:
        export(args.new_csv)
    for scene, slots in SCENES.items():
        rows = run(slots)
        print(scene, rows[-1][9], sum(r[7] == "ok" for r in rows))
