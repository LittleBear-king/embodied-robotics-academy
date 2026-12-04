"""Integer-only classroom mapping and audit; no byte construction or I/O."""
from dataclasses import dataclass, replace
from typing import Optional


CLASSIC = tuple(range(9)) + (8,) * 7
FD = tuple(range(9)) + (12, 16, 20, 24, 32, 48, 64)
TABLES = {"classic_data": CLASSIC, "fd_data": FD}


def mapping(fmt):
    if fmt not in TABLES:
        raise ValueError("data frame format required")
    return TABLES[fmt]


def count(value, ceiling=None):
    return type(value) is int and value >= 0 and (ceiling is None or value <= ceiling)


def decode(fmt, raw):
    table = mapping(fmt)
    if not count(raw, 15):
        raise ValueError("raw code outside classroom domain")
    return table[raw]


def reverse(fmt, octets):
    table = mapping(fmt)
    if not count(octets):
        raise ValueError("invalid byte count")
    return tuple(code for code, length in enumerate(table) if length == octets)


def plan(fmt, wanted, policy):
    table = mapping(fmt)
    if not count(wanted) or policy not in ("exact", "allow_extra"):
        raise ValueError("invalid classroom planning request")
    if policy == "exact":
        candidates = reverse(fmt, wanted)
        if not candidates:
            return None
        return candidates[0], wanted, 0
    selected = next((length for length in table if length >= wanted), None)
    if selected is None:
        return None
    return reverse(fmt, selected)[0], selected, selected - wanted


@dataclass(frozen=True)
class Row:
    fmt: str = "fd_data"
    source_kind: str = "raw_code"
    value: int = 9
    visible: Optional[int] = 12
    has_full_coverage: bool = True
    classic_raw_hint: Optional[int] = None
    useful: Optional[int] = None


def audit(row):
    if row.fmt not in TABLES or row.source_kind not in ("raw_code", "byte_length"):
        return "context_unknown", None, None
    if not count(row.value):
        return "bad_primary", None, None
    if row.source_kind == "raw_code":
        if row.value > 15:
            return "bad_primary", None, None
        length, raw = decode(row.fmt, row.value), row.value
    else:
        if not reverse(row.fmt, row.value):
            return "not_a_wire_data_length", None, None
        length, raw = row.value, None
    if row.classic_raw_hint is not None:
        h = row.classic_raw_hint
        if not (row.fmt == "classic_data" and row.source_kind == "byte_length"
                and length == 8 and count(h, 15) and h >= 9):
            return "inapplicable_hint", length, raw
        raw = h
    if row.visible is None:
        return "observation_missing", length, raw
    if not count(row.visible):
        return "bad_visible_count", length, raw
    if row.visible > length:
        return "visible_excess", length, raw
    if type(row.has_full_coverage) is not bool:
        return "coverage_unknown", length, raw
    if not row.has_full_coverage:
        return "coverage_incomplete", length, raw
    if row.visible < length:
        return "visible_short", length, raw
    if row.useful is not None and not count(row.useful, length):
        return "bad_useful_claim", length, raw
    return "length_consistent_only", length, raw


def check():
    d = Row()
    classic = Row("classic_data", "byte_length", 8, 8)
    cases = [
        (decode("classic_data", 12), 8),
        (decode("fd_data", 12), 24),
        (decode("fd_data", 9), 12),
        (tuple(decode("fd_data", c) for c in range(9, 16)),
         (12, 16, 20, 24, 32, 48, 64)),
        (tuple(decode("classic_data", c) for c in range(9, 16)), (8,)*7),
        (reverse("fd_data", 12), (9,)),
        (reverse("fd_data", 9), ()),
        (reverse("classic_data", 8), tuple(range(8, 16))),
        (plan("classic_data", 8, "exact"), (8, 8, 0)),
        (plan("classic_data", 9, "allow_extra"), None),
        (plan("fd_data", 0, "allow_extra"), (0, 0, 0)),
        (plan("fd_data", 9, "exact"), None),
        (plan("fd_data", 9, "allow_extra"), (9, 12, 3)),
        (plan("fd_data", 11, "allow_extra"), (9, 12, 1)),
        (plan("fd_data", 12, "exact"), (9, 12, 0)),
        (plan("fd_data", 13, "allow_extra"), (10, 16, 3)),
        (plan("fd_data", 25, "allow_extra"), (13, 32, 7)),
        (plan("fd_data", 33, "allow_extra"), (14, 48, 15)),
        (plan("fd_data", 49, "allow_extra"), (15, 64, 15)),
        (plan("fd_data", 64, "exact"), (15, 64, 0)),
        (plan("fd_data", 65, "allow_extra"), None),
        (audit(d), ("length_consistent_only", 12, 9)),
        (audit(replace(d, fmt="unknown")), ("context_unknown", None, None)),
        (audit(replace(d, source_kind="ambiguous")), ("context_unknown", None, None)),
        (audit(replace(d, value=16)), ("bad_primary", None, None)),
        (audit(replace(d, value=True)), ("bad_primary", None, None)),
        (audit(replace(d, source_kind="byte_length", value=9)), ("not_a_wire_data_length", None, None)),
        (audit(replace(d, source_kind="byte_length", value=12)), ("length_consistent_only", 12, None)),
        (audit(replace(d, visible=None)), ("observation_missing", 12, 9)),
        (audit(replace(d, visible=-1)), ("bad_visible_count", 12, 9)),
        (audit(replace(d, visible=11)), ("visible_short", 12, 9)),
        (audit(replace(d, visible=11, has_full_coverage=False)), ("coverage_incomplete", 12, 9)),
        (audit(replace(d, has_full_coverage=False)), ("coverage_incomplete", 12, 9)),
        (audit(replace(d, has_full_coverage=None)), ("coverage_unknown", 12, 9)),
        (audit(replace(d, visible=13)), ("visible_excess", 12, 9)),
        (audit(replace(d, useful=13)), ("bad_useful_claim", 12, 9)),
        (audit(replace(d, useful=11)), ("length_consistent_only", 12, 9)),
        (audit(classic), ("length_consistent_only", 8, None)),
        (audit(replace(classic, classic_raw_hint=15)), ("length_consistent_only", 8, 15)),
        (audit(replace(classic, classic_raw_hint=8)), ("inapplicable_hint", 8, None)),
        (audit(replace(classic, fmt="fd_data", classic_raw_hint=15)), ("inapplicable_hint", 8, None)),
        (audit(replace(classic, source_kind="raw_code", value=15)), ("length_consistent_only", 8, 15)),
        (audit(Row("fd_data", "raw_code", 0, 0)), ("length_consistent_only", 0, 0)),
    ]
    for i, (got, expected) in enumerate(cases, 1):
        assert got == expected, (i, got, expected)
    malformed = (
        lambda: decode("remote", 0), lambda: decode("fd_data", -1),
        lambda: decode("fd_data", 16), lambda: decode("fd_data", "9"),
        lambda: reverse("classic_data", -1), lambda: plan("fd_data", 11, "implicit"),
    )
    for fn in malformed:
        try:
            fn()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input accepted")
    checked = 0
    for fmt, table in TABLES.items():
        for c in range(16):
            length = decode(fmt, c)
            assert c in reverse(fmt, length)
            assert decode(fmt, plan(fmt, length, "exact")[0]) == length
            checked += 1
        for wanted in range(66):
            legal = [n for n in set(table) if n >= wanted]
            selected = plan(fmt, wanted, "allow_extra")
            exact = plan(fmt, wanted, "exact")
            assert bool(exact) == (wanted in table)
            if legal:
                _, length, extra = selected
                assert length == min(legal) and extra == length - wanted
            else:
                assert selected is None
            checked += 1
    print(f"PASS: {len(cases)+len(malformed)} fixed checks and {checked} table sweeps")
    print("DLC / Classic bytes / FD bytes")
    for c in range(16):
        print(c, CLASSIC[c], FD[c])


if __name__ == "__main__":
    check()
