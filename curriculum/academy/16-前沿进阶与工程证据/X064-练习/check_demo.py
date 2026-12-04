import json
from pathlib import Path
import sys

# Independent paper strips per identity, no transition code from lab.
fields = ("accept","start","done","cancel","reject","request_cancel")
common = dict(zip(fields, (4,4,4,0,0,0)))
expected = {
    "spread": {"reason": None, "counts": common,
               "snapshots": [[0,[],["A"]],[1,[],["B"]],[2,[],["C"]],[3,[],["D"]],
                             [4,[],[]],[5,[],[]],[6,[],[]]],
               "areas": [0,4,4], "residences": {job:[1,True] for job in "ABCD"}},
    "burst": {"reason": None, "counts": common,
              "snapshots": [[0,["B","C","D"],["A"]],[1,["C","D"],["B"]],[2,["D"],["C"]],
                            [3,[],["D"]],[4,[],[]],[5,[],[]],[6,[],[]]],
              "areas": [6,4,10], "residences": {"A":[1,True],"B":[2,True],"C":[3,True],"D":[4,True]}},
    "mixed": {"reason": None, "counts": dict(zip(fields, (5,3,2,1,1,1))),
              "snapshots": [[0,["B"],["A"]],[1,["B","C"],["A"]],[2,["B","C"],["A"]],
                            [3,["D"],["B"]],[4,[],["D"]],[5,["E"],["D"]],[6,["E"],["D"]]],
              "areas": [7,6,13], "residences": {"A":[3,True],"B":[4,True],"C":[2,True],
                                               "D":[3,False],"E":[1,False]}},
    "wrong_epoch": {"reason": "wrong_epoch", "counts": None, "snapshots": None, "areas": None, "residences": None},
}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent paper strips differ")
print("independent paper strips agree")
