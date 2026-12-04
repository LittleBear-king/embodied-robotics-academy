"""Deterministic synthetic auxiliary-device ledger; no device access."""
from dataclasses import dataclass, asdict
from pathlib import Path
import json


@dataclass
class State:
    initialized: bool = False
    init_failed: bool = False
    visible: bool = False
    ever_added: bool = False
    enabled: bool = False
    add_failed: bool = False
    withdrawn: bool = False
    owner: bool = False
    reader: bool = False
    ever_held: bool = False
    released: bool = False

    def step(self, event):
        if self.released or self.init_failed:
            return False
        if event == "F" and not self.initialized:
            self.init_failed = True
        elif event == "I" and not self.initialized:
            self.initialized = self.owner = True
        elif event == "A" and self.owner and not self.ever_added and not self.add_failed:
            self.visible = self.ever_added = True
        elif event == "X" and self.owner and not self.ever_added and not self.add_failed:
            self.add_failed = True
        elif event == "P" and self.visible and not self.enabled:
            self.enabled = True
        elif event == "G" and self.visible and not self.ever_held:
            self.reader = self.ever_held = True
        elif event == "D" and self.visible:
            self.visible = self.enabled = False
            self.withdrawn = True
        elif event == "U" and self.owner and (self.withdrawn or self.add_failed):
            self.owner = False
        elif event == "Q" and self.reader and self.withdrawn:
            self.reader = False
        elif event == "R" and self.initialized and not self.owner and not self.reader:
            self.released = True
        else:
            return False
        return True


def replay(events):
    state = State()
    for i, event in enumerate(events, 1):
        if not state.step(event):
            return "invalid", i, state
    return ("complete" if state.released or state.init_failed else "prefix", None, state)


def main():
    cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in cases:
        events = case["events"]
        result, failure, final = replay(events)
        p_result, p_failure, prefix = replay(events[:case["prefix"]])
        print(json.dumps(dict(name=case["name"], status=result, failure=failure,
                              final=asdict(final), prefix_status=p_result,
                              prefix_failure=p_failure, prefix=asdict(prefix)),
                         sort_keys=True))


if __name__ == "__main__":
    main()
