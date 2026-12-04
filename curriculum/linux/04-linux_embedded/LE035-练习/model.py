"""Synthetic device/attachment/work/reference state ledger."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path


@dataclass
class Device:
    phase: str = "idle"
    prepared: bool = False
    work: bool = False
    observer: bool = True
    attempts: int = 0
    attachments: int = 0

    def advance(self, event):
        current = self.phase
        if current == "released":
            return False
        if event == "X" and self.observer:
            self.observer = False
        elif event == "P" and current in ("idle", "waiting"):
            self.phase = "probing"
            self.attempts += 1
        elif event == "S" and current == "probing" and not self.prepared:
            self.prepared = True
        elif event == "Z" and current == "probing" and self.prepared:
            self.prepared = False
        elif event == "C" and current == "probing":
            self.phase = "bound"
            self.attachments += 1
        elif event in ("D", "F") and current == "probing" and not self.prepared:
            self.phase = "waiting" if event == "D" else "idle"
        elif event == "A" and current == "waiting":
            self.phase = "idle"
        elif event == "T" and current == "bound" and not self.work:
            self.work = True
        elif event == "B" and current == "bound":
            self.phase = "draining"
        elif event == "Q" and current in ("bound", "draining") and self.work:
            self.work = False
        elif event == "M" and current == "draining" and not self.work:
            self.phase = "idle"
            self.prepared = False
        elif event == "U" and current == "idle":
            self.phase = "unregistered"
        elif event == "R" and current == "unregistered" and not self.observer:
            self.phase = "released"
        else:
            return False
        return True


def replay(events):
    state = Device()
    for i, event in enumerate(events, 1):
        if not state.advance(event):
            return "invalid", i, state
    return ("complete" if state.phase == "released" else "prefix"), None, state


def main():
    rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for row in rows:
        result, at, state = replay(row["events"])
        print(json.dumps(dict(name=row["name"], result=result, invalid_at=at, state=asdict(state)),
                         sort_keys=True))


if __name__ == "__main__":
    main()
