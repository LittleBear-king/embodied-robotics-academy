from itertools import product

KEY = ("pod-A", "unit-new", 7, "audit-Q")
FIELDS = {"profile": "p3", "scale": 250, "map": "m7"}
SOURCE = "device_snapshot"
STABLE = (40, 46)


def audit(rows, current=KEY, expected=FIELDS, start=40, end=46, identity="verified"):
    if identity != "verified":
        return ("BLOCKED" if identity == "wrong" else "UNPROVEN"), {}
    result = {}
    for name, want in expected.items():
        values = {row[4] for row in rows
                  if row[0] == current and row[1] == SOURCE
                  and start <= row[2] <= end and row[3] == name}
        result[name] = ("MISSING" if not values else "CONFLICT" if len(values) > 1
                        else "MATCH" if want in values else "DRIFT")
    statuses = set(result.values())
    status = ("CONFLICT" if "CONFLICT" in statuses else "DRIFT" if "DRIFT" in statuses
              else "UNPROVEN" if "MISSING" in statuses else "MATCHED")
    return status, result


def r(name, value, tick=42, source=SOURCE, key=KEY):
    return key, source, tick, name, value


def main():
    base = [r(k, v) for k, v in FIELDS.items()]
    other = ("pod-B", "unit-new", 7, "audit-Q")
    old_unit = ("pod-A", "unit-old", 7, "audit-Q")
    old_era = ("pod-A", "unit-new", 6, "audit-Q")
    old_batch = ("pod-A", "unit-new", 7, "audit-P")

    def only(n, *args, **kwargs):
        return [row for row in base if row[3] != n] + [r(n, *args, **kwargs)]

    cases = [
        (base, "MATCHED"),
        (base[::-1], "MATCHED"),
        (base+base, "MATCHED"),
        (base[:-1], "UNPROVEN"),
        (only("scale", 251), "DRIFT"),
        (only("map", "m8"), "DRIFT"),
        (only("profile", "p2"), "DRIFT"),
        (only("scale", 250, source="offline_default"), "UNPROVEN"),
        (only("scale", 250, source="write_receipt"), "UNPROVEN"),
        (only("scale", 250, source="cached_snapshot"), "UNPROVEN"),
        (only("scale", 250, tick=39), "UNPROVEN"),
        (only("scale", 250, tick=40), "MATCHED"),
        (only("scale", 250, tick=46), "MATCHED"),
        (only("scale", 250, tick=47), "UNPROVEN"),
        (only("scale", 250, key=other), "UNPROVEN"),
        (only("scale", 250, key=old_unit), "UNPROVEN"),
        (only("scale", 250, key=old_era), "UNPROVEN"),
        (only("scale", 250, key=old_batch), "UNPROVEN"),
        (base+[r("scale", 251)], "CONFLICT"),
        (base+[r("scale", 251, key=old_era)], "MATCHED"),
        (base+[r("spare", 999)], "MATCHED"),
        ([r("scale", 251)], "DRIFT"),
    ]
    for i, (rows, want) in enumerate(cases, 1):
        got, result = audit(rows)
        if got != want or set(result) != set(FIELDS):
            raise AssertionError((i, got, result, want))
    if audit(base, identity="wrong") != ("BLOCKED", {}):
        raise AssertionError("wrong identity")
    if audit(base, identity="missing") != ("UNPROVEN", {}):
        raise AssertionError("missing identity")
    if audit([r("scale", 251)])[1] != {
            "profile": "MISSING", "scale": "DRIFT", "map": "MISSING"}:
        raise AssertionError("independent field results")

    catalog = {
        "MISSING": (), "MATCH": (r("scale", 250),), "DRIFT": (r("scale", 251),),
        "CONFLICT": (r("scale", 251), r("scale", 250)),
    }
    grid = 0
    for expected_scale, mark, source, tick, key, duplicates in product(
            (250, 251), catalog, (SOURCE, "cached_snapshot", "write_receipt"),
            range(38, 49), (KEY, other, old_unit, old_era, old_batch), (1, 3)):
        rows = list(catalog[mark])
        candidate = [(key, source, tick, x[3], x[4]) for x in rows] * duplicates
        permitted = set(product((KEY,), (SOURCE,), range(STABLE[0], STABLE[1]+1)))
        allowed = (key, source, tick) in permitted
        tag = mark if allowed else "MISSING"
        if expected_scale == 251:
            tag = {"MATCH": "DRIFT", "DRIFT": "MATCH"}.get(tag, tag)
        gate_table = dict(MATCH="MATCHED", MISSING="UNPROVEN",
                          DRIFT="DRIFT", CONFLICT="CONFLICT")
        final, fields = audit([base[0], base[2]] + candidate,
                              expected={**FIELDS, "scale": expected_scale})
        if final != gate_table[tag] or fields["scale"] != tag:
            raise AssertionError((expected_scale, mark, source, tick, key, final, fields))
        grid += 1
    print("SYNTHETIC ONLY: fictional reconnect receipts; no host clock, network, or devices")
    print(f"PASS: {len(cases)+3} fixed cases; {grid} independent receipt contrasts")


if __name__ == "__main__":
    main()
