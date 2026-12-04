"""Synthetic in-memory clip lifecycle, no real clock or external input."""
import argparse
import csv
from pathlib import Path

STAGES = ("enter", "hold", "exit")
EVENTS = ("done", "cancel", "enter_timeout", "hold_timeout", "exit_timeout", "old_done")
SEQUENCES = (
    ("normal", ("done", "done", "done", "done")),
    ("enter_cancel", ("cancel", "done", "cancel")),
    ("hold_cancel", ("done", "cancel", "hold_timeout")),
    ("exit_cancel", ("done", "done", "cancel", "done")),
    ("same_tick_cancel_first", ("done", "done", "cancel", "done")),
    ("same_tick_done_first", ("done", "done", "done", "cancel")),
    ("stale", ("old_done", "done", "old_done", "done", "old_done", "done")),
    ("wrong_timeout", ("hold_timeout", "done", "exit_timeout", "done", "enter_timeout", "done")),
    ("enter_timeout", ("enter_timeout", "done", "cancel")),
    ("hold_timeout", ("done", "hold_timeout", "done")),
    ("exit_timeout", ("done", "done", "exit_timeout", "done")),
    ("open_prefix", ("done", "old_done")),
)
# Identical adjacent done names denote different phase tokens in the fixture.
# The stale variant uses a distinct generation. The duplicate test below
# explicitly replays an identical event, including its phase token.
def replay(events):
    active = 0
    rows = []
    for generation, phase, event in events:
        before = STAGES[active] if active < 3 else "terminal"
        if generation != 2:
            outcome = "stale"
        elif active >= 3:
            outcome = "already_terminal"
        elif phase != before:
            outcome = "wrong_phase"
        elif event == "done":
            active += 1
            outcome = "completed" if active == 3 else "phase_completed"
        elif event in ("cancel", "timeout"):
            active = 3
            outcome = "cancelled" if event == "cancel" else "timed_out"
        else:
            raise ValueError(event)
        after = STAGES[active] if active < 3 else "terminal"
        rows.append((generation, phase, event, before, outcome, after))
    return rows


def materialize(events):
    i = 0
    for event in events:
        phase = STAGES[min(i, 2)]
        if event == "old_done":
            yield (1, phase, "done")
        elif event.endswith("_timeout"):
            p = event.split("_")[0]
            yield (2, p, "timeout")
            if p == phase:
                i = 3
        else:
            yield (2, phase, event)
            if event == "done":
                i += 1
            elif event == "cancel":
                i = 3


def naive(events):
    phase = 0
    finishes = []
    for generation, token, event in events:
        if event == "done":
            phase += 1
            if phase >= 3:
                finishes.append("completed")
        else:
            finishes.append("cancelled" if event == "cancel" else "timed_out")
    return finishes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir", type=Path)
    args = parser.parse_args()
    tests = [(name, list(materialize(events))) for name, events in SEQUENCES]
    tests += [("replayed_phase", [(2, "enter", "done"), (2, "enter", "done"),
                                   (2, "hold", "done"), (2, "exit", "done")])]
    expected = (
        "completed", "cancelled", "cancelled", "cancelled", "cancelled",
        "completed", "completed", "completed", "timed_out", "timed_out",
        "timed_out", "open", "completed",
    )
    detail, summary = [], []
    for (case, events), exp in zip(tests, expected):
        rows = replay(events)
        finishes = [row[4] for row in rows if row[4] in {"completed", "cancelled", "timed_out"}]
        bad = naive(events)
        if finishes != ([] if exp == "open" else [exp]):
            raise RuntimeError((case, finishes))
        if any(row[4] in {"stale", "wrong_phase", "already_terminal"} and row[3] != row[5] for row in rows):
            raise RuntimeError(case)
        for index, row in enumerate(rows):
            detail.append((case, index, *row))
        summary.append((case, exp, len(finishes), len(bad), ";".join(bad)))
    if args.new_dir:
        args.new_dir.mkdir()
        for basename, header, rows in (
            ("events.csv", ("case", "order", "generation", "phase_token", "event",
                            "before", "outcome", "after"), detail),
            ("cases.csv", ("case", "state", "terminal_count", "naive_count", "naive_outcomes"), summary),
        ):
            with (args.new_dir / basename).open("x", encoding="utf-8", newline="") as stream:
                out = csv.writer(stream, lineterminator="\n")
                out.writerow(header)
                out.writerows(rows)
    print(f"{len(tests)} synthetic cases; {len(detail)} events; {sum(r[2] for r in summary)} terminal events")


if __name__ == "__main__":
    main()
