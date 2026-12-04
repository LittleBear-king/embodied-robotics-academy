"""Integer clock-slot contract; no device access."""
import json
from pathlib import Path
from fractions import Fraction

FIXTURE = Path(__file__).with_name("cases.json")

def waveform(mode):
    if mode not in (0, 1, 2, 3):
        raise ValueError("mode")
    idle, phase = divmod(mode, 2)
    leading, trailing = ("fall", "rise") if idle else ("rise", "fall")
    return idle, leading, trailing, (leading, trailing)[phase]

SPEC = (("command", 8, 1, True), ("wait", 8, 1, True), ("response", 12, 4, False))

def assess(mode, cs, supports, stages):
    gates = [None if mode is None else mode == 3,
             None if cs is None else cs == "low", supports, len(stages) == 3]
    offset = 0
    spans = []
    for idx, row in enumerate(stages):
        role, bits, size, continuous = row
        expected = SPEC[idx] if idx < len(SPEC) else None
        if expected is None:
            gates.append(False)
        else:
            gates.extend(None if value is None else value == target
                         for value, target in zip(row, expected))
        slot = {8: 1, 12: 2}.get(bits)
        if bits is None or size is None:
            offset = None
        elif slot is None or type(size) is not int or size <= 0 or size % slot:
            gates.append(False)
            offset = None
        elif offset is not None:
            end = offset + (size // slot) * bits
            spans.append((role, offset, end))
            offset = end
    state = "reject" if False in gates else "unknown" if None in gates else "pass"
    return {"state": state, "cycles": offset, "spans": spans}

def analyze():
    fixture = json.loads(FIXTURE.read_text())
    out = {}
    for name, v in fixture["variants"].items():
        rows = [row[:] for row in fixture["stage"]]
        if "gap" in v:
            rows[0][-1] = v["gap"]
        if "length" in v:
            rows[-1][2] = v["length"]
        if v.get("omit_wait"):
            del rows[1]
        out[name] = assess(v.get("mode",3),v.get("cs","low"),v.get("supports",True),rows)
    return {"window_us":str(Fraction(out["good"]["cycles"],4) + 5), "cases":out}

if __name__ == "__main__":
    print(json.dumps(analyze(),sort_keys=True))
