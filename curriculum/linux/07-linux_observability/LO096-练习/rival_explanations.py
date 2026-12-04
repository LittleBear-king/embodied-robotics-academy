import argparse
import json


def require(condition, name):
    if not condition:
        raise ValueError(name)


def classify(a, b):
    if a >= 8 and b <= 4:
        return "A"
    if b >= 8 and a <= 4:
        return "B"
    return "mixed"


def by_subtraction(total, interval):
    lo, hi = (0, total) if interval is None else interval
    return tuple((a, total - a) for a in range(max(0, lo), min(hi, total) + 1))


def by_enumeration(total, interval):
    return tuple((a, b) for a in range(total + 1) for b in range(total + 1)
                 if a + b == total and
                 (interval is None or interval[0] <= a <= interval[1]))


def decision(total, witness):
    if witness is None:
        mode, interval = "absent", None
    else:
        name, clock, lo, hi = witness
        if name != "fixture-1" or clock != "paper-clock-v1":
            mode, interval = "ineligible", None
        elif not (type(lo) is int and type(hi) is int and 0 <= lo <= hi):
            return ["invalid", []]
        else:
            mode, interval = "bounded", (lo, hi)
    candidates = by_subtraction(total, interval)
    require(candidates == by_enumeration(total, interval), "independent enumeration")
    labels = sorted({classify(a, b) for a, b in candidates})
    return [mode if candidates else "contradiction", labels]


def report():
    def fixture(lo, hi):
        return ("fixture-1", "paper-clock-v1", lo, hi)
    cases = [
        (None, ["absent", ["A", "B", "mixed"]]),
        (fixture(8, 9), ["bounded", ["A"]]),
        (fixture(3, 4), ["bounded", ["B"]]),
        (fixture(4, 8), ["bounded", ["A", "B", "mixed"]]),
        (fixture(5, 7), ["bounded", ["mixed"]]),
        (fixture(13, 14), ["contradiction", []]),
        (fixture(8, 7), ["invalid", []]),
        (("fixture-2", "paper-clock-v1", 8, 9), ["ineligible", ["A", "B", "mixed"]]),
        (("fixture-1", "other-clock", 8, 9), ["ineligible", ["A", "B", "mixed"]]),
        (fixture(4, 5), ["bounded", ["B", "mixed"]]),
    ]
    checked = []
    for witness, expected in cases:
        found = decision(12, witness)
        require(found == expected, "expected case")
        checked.append(found)
    worlds = [(9, 3), (3, 9), (6, 6)]
    require(len({sum(world) for world in worlds}) == 1, "same projection")
    require({classify(*world) for world in worlds} == {"A", "B", "mixed"}, "rivals")
    count = 0
    for total in range(17):
        for low in range(19):
            for high in range(low, 19):
                interval = (low, high)
                require(by_subtraction(total, interval) == by_enumeration(total, interval),
                        "independent grid")
                count += 1
    return {"case_results": checked, "grid": count, "total": 12,
            "worlds": worlds, "real_measurement": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
