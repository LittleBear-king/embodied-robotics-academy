from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Row:
    serial: str
    stage: str
    event: str
    parent: str
    time: int
    config: str
    ref: str


STAGES = ("material", "assembly", "inspect", "pack", "dispatch")
CASES = {
    "d01": tuple(Row("d01", s, f"a{i}", f"a{i-1}" if i else "", i + 1,
                     "c1", f"e{i}") for i, s in enumerate(STAGES)),
    "d02": tuple(Row("d02", s, f"b{i}", f"b{i-1}" if i else "", i + 1,
                     "c2", f"f{i}") for i, s in enumerate(STAGES)),
}
REFS = {(row.serial, row.stage, row.config, row.ref)
        for rows in CASES.values() for row in rows}


def trace(serial, rows, refs):
    errors = set()
    if tuple(x.stage for x in rows) != STAGES:
        errors.add("stage_chain")
    if len({x.event for x in rows}) != len(rows):
        errors.add("event_identity")
    for i, row in enumerate(rows):
        if row.serial != serial:
            errors.add("serial")
        if (row.parent != (rows[i-1].event if i else "")
                or (i and row.time <= rows[i-1].time)):
            errors.add("edge")
        if (row.serial, row.stage, row.config, row.ref) not in refs:
            errors.add("evidence_match")
        if i and row.config != rows[0].config:
            errors.add("configuration")
    return frozenset(errors)


def main():
    a,b = CASES.values()
    assert trace("d01", a, REFS) == set()
    assert trace("d02", b, REFS) == set()
    print("PASS separate synthetic chains independently trace through all stages")
    drop = a[:2] + a[3:]
    assert trace("d01", drop, REFS) == {"stage_chain","edge"}
    print("PASS dispatch evidence stays present but missing inspect breaks chain")
    ref = a[:2] + (replace(a[2], ref=b[2].ref),) + a[3:]
    assert trace("d01", ref, REFS) == {"evidence_match"}
    print("PASS evidence from another serial is not transferable")
    config = a[:2] + (replace(a[2], config="c2"),) + a[3:]
    assert trace("d01", config, REFS) == {"evidence_match","configuration"}
    reverse = a[:3] + (replace(a[3], time=2),) + a[4:]
    assert trace("d01", reverse, REFS) == {"edge"}
    print("PASS same endpoint leaves configuration and chronological witnesses relevant")
    orphan = a[:3] + (b[3],) + a[4:]
    assert trace("d01", orphan, REFS) == {"serial","configuration","edge"}
    print("PASS a valid row for another serial still cannot close this journey")


if __name__ == "__main__":
    main()

