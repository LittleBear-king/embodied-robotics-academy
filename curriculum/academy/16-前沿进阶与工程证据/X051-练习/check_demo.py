import json
from pathlib import Path
import sys

# Hand table: count colored cells on separate ten-column grids, no import from lab.
table = {
    "core": (["4/5", "2/3", "1", "4/5"], ["2/3", "1"], 4, "all"),
    "split": (["3/5", "1/2", "3/4", "3/5"], ["1/2", "3/4"], 1, "mixed"),
    "adjacent": (["0", "0", "0", "0"], ["0", "0"], 0, "none"),
    "hull": (["5/6", "1", "2/3", "5/6"], ["2/3", "1"], 4, "all"),
}
expected = {"reference": [[1, 6], [1, 7], [2, 6], [2, 7]], "threshold": "2/3",
            "scene_results": {k: dict(zip(("scores", "range", "meets", "status"), row))
                              for k, row in table.items()},
            "unsupported": {"no_end_witness": None, "clock_disagreement": None}}
target = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if type(target) is not dict or json.dumps(target, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("manual grid disagrees")
print("manual grid agrees")
