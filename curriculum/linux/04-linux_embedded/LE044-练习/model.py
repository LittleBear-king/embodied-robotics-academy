"""GPIO evidence card with no system or device operations."""
import json
from pathlib import Path

OFFSETS = (7, 2, 9)
FIXTURE = Path(__file__).with_name("cases.json")
DEFAULT = dict(chip="A",generation=1,epoch=1,time=15,mask=5,bits=4,
               offset=9,path="sample",low=True,ok=True)

def assess(card):
    frame = (card["chip"],card["generation"],card["epoch"],card["time"],card["ok"],card["mask"])
    wanted = ("A",1,1,range(10,20),True,range(8))
    invalid = [v is not None and (v not in w if isinstance(w, range) else v != w)
               for v,w in zip(frame,wanted)]
    target = card["offset"]
    if any(invalid) or (target is not None and target not in OFFSETS):
        return "reject",None,None
    if None in frame or target is None or card["bits"] is None:
        return "unknown",None,None
    position = 1 << OFFSETS.index(target)
    if not card["mask"] & position:
        return "unknown",None,None
    active = int(bool(card["bits"] & position))
    if card["path"] != "sample" or card["low"] is None:
        return "logical",active,None
    electrical = active ^ card["low"]
    return "sampling",active,("low","high")[electrical]

def report():
    return {k:assess(DEFAULT | v) for k,v in json.loads(FIXTURE.read_text())["variants"].items()}

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True))
