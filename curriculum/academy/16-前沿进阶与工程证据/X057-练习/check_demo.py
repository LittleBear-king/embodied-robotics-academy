import json
from pathlib import Path
import sys

# Independent folded-paper distances. Same sign adds 1+1+1;
# opposite signs add card magnitudes 4 and/or 7.
mat = [[0, 3, 8, 11], [3, 0, 11, 14], [8, 11, 0, 3], [11, 14, 3, 0]]
both = [[0, 2], [0, 3], [1, 2], [1, 3]]
bridge = [r + [tail] for r, tail in zip(mat, [4, 7, 4, 7])] + [[4, 7, 4, 7, 0]]


def row(center_ids, memberships):
    return {"medoids": center_ids, "nearest_sets": memberships}


expected = {
    "aligned_k1": {"matrix": mat, "cost": 22, "winners": [row([0], [[0], [0], [0], [0]]),
                                                                        row([2], [[2], [2], [2], [2]])]},
    "aligned_k2": {"matrix": mat, "cost": 6, "winners": [
        row([0, 2], [[0], [0], [2], [2]]), row([0, 3], [[0], [0], [3], [3]]),
        row([1, 2], [[1], [1], [2], [2]]), row([1, 3], [[1], [1], [3], [3]])]},
    "endpoint_k2": {"matrix": [[0, 0, 0, 0]] * 4, "cost": 0, "winners": [
        row([0, 1], [[0, 1]] * 4), row([0, 2], [[0, 2]] * 4), row([0, 3], [[0, 3]] * 4),
        row([1, 2], [[1, 2]] * 4), row([1, 3], [[1, 3]] * 4), row([2, 3], [[2, 3]] * 4)]},
    "bridge_k2": {"matrix": bridge, "cost": 10, "winners": [
        row([0, 2], [[0], [0], [2], [2], [0, 2]]), row([0, 3], [[0], [0], [3], [3], [0]]),
        row([1, 2], [[1], [1], [2], [2], [2]])]},
}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
