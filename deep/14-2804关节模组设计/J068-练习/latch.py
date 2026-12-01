"""Fictional observation state only; no physical resetting, control or I/O."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Record:
    tick: int
    beat: bool
    source_class: str
    upstream_requested: bool = False
    independent_review_note: bool = False


def replay(records):
    last_beat = None
    last = None
    pending = set()
    history = set()
    quiet = 0
    data = []
    for row in records:
        if type(row.tick) is not int or (last is not None and row.tick != last + 1):
            raise ValueError("complete fictional grid required")
        last = row.tick
        if row.beat:
            last_beat = row.tick
        failures = set()
        if last_beat is None or row.tick-last_beat > 2:
            failures.add("beat_not_current")
        if row.source_class != "paper_ok":
            failures.add("paper_undervoltage" if row.source_class == "paper_low" else "source_unknown")
        if failures:
            history |= failures
            pending |= failures
            quiet = 0
            status = "event_latched_in_paper"
        elif pending:
            quiet += 1
            if quiet >= 3 and row.independent_review_note:
                pending.clear()
                status = "paper_event_reviewed"
            else:
                status = "await_paper_review"
        else:
            status = "no_pending_paper_event"
        data.append((status, tuple(sorted(pending)), tuple(sorted(history))))
    return data


if __name__ == '__main__':
    rows = [Record(0, True, "paper_ok"), Record(1, False, "paper_ok"),
            Record(2, False, "paper_ok", True), Record(3, False, "paper_low", True),
            Record(4, True, "paper_ok", True, True), Record(5, True, "paper_ok", True),
            Record(6, True, "paper_ok", True),
            Record(7, True, "paper_ok", False, True)]
    print("SYNTHETIC ONLY. No device permission.")
    for row, observed in zip(rows, replay(rows)):
        print(row.tick, observed)
