import json

import numpy as np


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


records = [
    ("A", ("board-r2", "bundle-a", "accessory-present", "software-a"),
     [5, 8, 12, 9, 6, 3],
     [0, 1, 1, 1, 0, 0], [0, 0, 1, 0, 1, 0]),
    ("B", ("board-r2", "bundle-b", "accessory-present", "software-b"),
     [4, 5, 7, 6, 5, 4],
     [0, 1, 1, 1, 0, 1], [1, 1, 1, 1, 1, 0]),
    ("C", ("board-r2", "bundle-b", None, "software-b"),
     [4, 5, 7, 6, 5, 4],
     [0, 1, 1, 1, 0, 1], [1, 1, 1, 1, 1, 0]),
]
hand = {"A": (12, [2], [(2, 3)]), "B": (7, [1, 2, 3], [(1, 4)])}


def time_windows(ids):
    out = []
    for i in ids:
        if out and out[-1][1] == i:
            out[-1] = (out[-1][0], i + 1)
        else:
            out.append((i, i + 1))
    return out


def review(doc):
    name, config, workload, qualifier, observation = doc
    if any(x is None for x in config):
        return {"fixture_review": "CORE_CONFIGURATION_UNKNOWN", "symbolic_windows": None}
    x = np.array(workload)
    flags = (np.array(qualifier) == 1) & (np.array(observation) == 1)
    ids = np.flatnonzero(flags).tolist()
    windows = time_windows(ids)
    reference = (max(workload), [i for i, (v, w) in enumerate(zip(qualifier, observation)) if v and w])
    check((int(x.max()), ids) == reference, "INDEPENDENT_PYTHON_AND_NUMPY")
    check((int(x.max()), ids, windows) == hand[name], "HAND_CASE")
    return {"nominal_load_proxy_peak": int(x.max()), "slots": ids, "symbolic_windows": windows,
            "fixture_review": "OFFLINE_CANDIDATE_ONLY"}


out = {row[0]: review(row) for row in records}
check(out["A"]["nominal_load_proxy_peak"] > out["B"]["nominal_load_proxy_peak"] and
      len(out["A"]["slots"]) < len(out["B"]["slots"]), "TOP_RANKS_DIFFER")
check(out["C"]["symbolic_windows"] is None, "MISSING_ACCESSORY_NOT_NO_WINDOW")
out["scope"] = "no instrumentation/emission quantity or physical qualification"
print(json.dumps(out, sort_keys=True))
