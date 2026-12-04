import json
from pathlib import Path

def review(model, sample):
    space, epoch, addr, length = sample
    limit, size = model["limit"], model["page_bytes"]
    if type(addr) is not int or type(length) is not int or not 0 <= addr < limit or not 0 <= length <= limit - addr:
        return "invalid-range", ()
    if length == 0:
        return "empty", ()
    snapshots = [s for s in model["snapshots"] if (s["space"], s["epoch"]) == (space, epoch)]
    if len(snapshots) != 1:
        return ("ambiguous-snapshot" if snapshots else "no-snapshot"), ()
    states = snapshots[0]["pages"]
    end = addr + length
    slices = []
    for p in range(addr // size, (end - 1) // size + 1):
        base = p * size
        lo, hi = max(addr, base) - base, min(end, base + size) - base
        slices.append((p, lo, hi, states.get(str(p), "unobserved")))
    return "split", tuple(slices)

def fixture():
    return json.loads(Path(__file__).with_name("model.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    data = fixture()
    for name, sample in data["samples"].items():
        print(name, *review(data, sample))
