from copy import deepcopy


BASE = {
    "packing": {
        "BOX-A": {"package_lot": "FOAM-32", "members": ("D01", "D02"), "seal": "SA"},
        "BOX-B": {"package_lot": "FOAM-41", "members": ("D03",), "seal": "SB"},
        "BOX-C": {"package_lot": "FOAM-41", "members": ("D04",), "seal": "SC"},
    },
    "handoff": {"BOX-A": (100, 140), "BOX-B": (100, 140), "BOX-C": (100, 140)},
    "logging": {
        "BOX-A": ((99, 20), (105, 20), (120, 31), (140, 22)),
        "BOX-B": ((99, 20), (113, 22), (139, 23)),
        "BOX-C": ((99, 19), (111, 20), (127, 21), (140, 22)),
    },
    "receiving": {
        "BOX-A": {"time": 140, "seal": "SA", "observed": "dent"},
        "BOX-B": {"time": 140, "seal": "SB2", "observed": "normal"},
        "BOX-C": {"time": 140, "seal": "SC", "observed": "normal"},
    },
}


def assess(records):
    lineage = {}
    status = {}
    for box, pack in records["packing"].items():
        for serial in pack["members"]:
            if serial in lineage:
                raise ValueError(f"ambiguous serial {serial}")
            lineage[serial] = (box, pack["package_lot"])

        start, end = records["handoff"][box]
        receive = records["receiving"][box]
        samples = records["logging"].get(box, ())
        reasons = set()
        times = tuple(t for t, _ in samples)
        if (not times or min(times) > start or max(times) < end
                or any(b - a > 20 or b <= a for a, b in zip(times, times[1:]))):
            reasons.add("COVERAGE_UNKNOWN")
        if any(start <= t <= end and temp > 30 for t, temp in samples):
            reasons.add("TRANSPORT_LIMIT_SIGNAL")
        if receive["time"] != end or receive["seal"] != pack["seal"]:
            reasons.add("IDENTITY_OR_HANDOFF_UNKNOWN")
        if receive["observed"] != "normal":
            reasons.add("RECEIVING_ANOMALY")
        status[box] = (frozenset(reasons),
                       "HOLD_IN_SIM" if reasons else "REVIEW_CANDIDATE_ONLY")
    return lineage, status


def main():
    lineage, statuses = assess(BASE)
    assert lineage["D02"] == ("BOX-A", "FOAM-32")
    assert {d for d, (_, lot) in lineage.items() if lot == "FOAM-41"} == {"D03", "D04"}
    print("PASS backward serial trace and forward packaging-batch scope")
    assert statuses["BOX-A"] == (
        frozenset({"TRANSPORT_LIMIT_SIGNAL", "RECEIVING_ANOMALY"}), "HOLD_IN_SIM")
    print("PASS abnormal receipt and observed excursion are separate; no cause assumed")
    assert statuses["BOX-B"] == (
        frozenset({"COVERAGE_UNKNOWN", "IDENTITY_OR_HANDOFF_UNKNOWN"}), "HOLD_IN_SIM")
    assert statuses["BOX-C"] == (frozenset(), "REVIEW_CANDIDATE_ONLY")
    print("PASS apparently normal receipt cannot erase seal gap or logger gap")
    swapped = deepcopy(BASE)
    swapped["receiving"]["BOX-C"]["time"] = 141
    assert assess(swapped)[1]["BOX-C"] == (
        frozenset({"IDENTITY_OR_HANDOFF_UNKNOWN"}), "HOLD_IN_SIM")
    print("PASS boundary mismatch alone holds an otherwise unremarkable synthetic parcel")
    swapped["packing"]["BOX-C"]["members"] += ("D02",)
    try:
        assess(swapped)
    except ValueError as exc:
        assert str(exc) == "ambiguous serial D02"
    else:
        raise AssertionError("duplicated identity was not rejected")
    print("PASS repeated serial is ambiguous rather than silently overwritten")


if __name__ == "__main__":
    main()

