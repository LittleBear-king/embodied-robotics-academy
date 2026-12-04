import argparse
import hashlib
import itertools
import json

EXPECTED_FILES = frozenset(("lesson", "lab"))
VERSION = "lo100-v1"
BOOK = ("a", "b", "c", "d")
BASE = (("c", 6), ("a", 0), ("b", 5))
DRIFT = (("b", 5), ("a", 1), ("c", 8))
GOLD = b'{"deadline":5,"rows":[["a",0],["b",5],["c",6],["d",null]],"version":"lo100-v1"}'
CHANGED = b'{"deadline":5,"rows":[["a",1],["b",5],["c",8],["d",null]],"version":"lo100-v1"}'


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_fixture(keys, raw):
    require(len(set(keys)) == len(keys) and set(keys) == set(BOOK), "plan membership")
    observed = {}
    for key, value in raw:
        require(key in keys and type(value) is int and 0 <= value <= 99, "invalid observation")
        require(key not in observed or value == observed[key], "identity conflict")
        observed[key] = value
    data = {"deadline": 5, "rows": [[k, observed.get(k)] for k in sorted(keys)],
            "version": VERSION}
    return json.dumps(data, separators=(",", ":"), sort_keys=True).encode("ascii")


def summarize(data):
    packet = json.loads(data)
    counts = {"timely": 0, "late": 0, "unknown": 0}
    for _, value in packet["rows"]:
        tag = "unknown" if value is None else "late" if value > packet["deadline"] else "timely"
        counts[tag] += 1
    return counts


def decide(members, scope, fixture, witness):
    if frozenset(members) != EXPECTED_FILES or len(members) != len(EXPECTED_FILES):
        return "bundle-membership"
    if scope != "synthetic":
        return "outside"
    if fixture != GOLD:
        return "input-mismatch"
    if witness == "conflict":
        return "conflict"
    if witness != "supported":
        return "pending"
    return "paper-ready"


def report():
    baseline = make_fixture(BOOK, BASE)
    drift = make_fixture(BOOK, DRIFT)
    tally = {"timely": 2, "late": 1, "unknown": 1}
    require(baseline == GOLD and drift == CHANGED, "independent bytes")
    require(summarize(baseline) == summarize(drift) == tally, "independent tallies")
    require(digest(baseline) != digest(drift), "different inputs")
    permutations = 0
    for keys in itertools.permutations(BOOK):
        for raw in itertools.permutations(BASE):
            require(make_fixture(keys, raw) == GOLD, "order")
            permutations += 1
    unit = ("lesson", "lab")
    cases = [
        (unit, "synthetic", GOLD, "supported", "paper-ready"),
        (unit, "synthetic", GOLD, "missing", "pending"),
        (unit, "synthetic", GOLD, "conflict", "conflict"),
        (unit, "synthetic", CHANGED, "supported", "input-mismatch"),
        (unit + ("extra",), "synthetic", GOLD, "supported", "bundle-membership"),
        (("lesson",), "synthetic", GOLD, "supported", "bundle-membership"),
        (("lesson", "lesson", "lab"), "synthetic", GOLD, "supported", "bundle-membership"),
        (unit, "outside", GOLD, "supported", "outside"),
        (("lab", "lesson"), "synthetic", GOLD, "supported", "paper-ready"),
    ]
    states = []
    for members, scope, fixture, witness, expectation in cases:
        actual = decide(members, scope, fixture, witness)
        require(actual == expectation, "wrong state")
        states.append(actual)
    ready = cells = 0
    for valid, synthetic, matched, support in itertools.product((False, True), repeat=4):
        got = decide(unit if valid else ("lesson",), "synthetic" if synthetic else "outside",
                     GOLD if matched else CHANGED, "supported" if support else "missing")
        require((got == "paper-ready") == (sum((valid, synthetic, matched, support)) == 4),
                "decision table")
        ready += got == "paper-ready"
        cells += 1
    return {"cases": states, "counterexample": digest(drift), "fixture": digest(baseline),
            "grid": cells, "grid_ready": ready, "permutations": permutations, "real_action": False,
            "scope": "synthetic", "summary": tally}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
