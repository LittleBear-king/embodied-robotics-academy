"""Count-only ISO FD classroom fixture. No bits, CRC values, frames, or I/O."""
from dataclasses import dataclass, replace
from typing import Optional


LEGAL = frozenset(tuple(range(9)) + (12, 16, 20, 24, 32, 48, 64))


def natural(x):
    return type(x) is int and x >= 0


def fields(octets):
    if not natural(octets) or octets not in LEGAL:
        raise ValueError("need a legal ISO FD data-field length")
    width = 17 if octets <= 16 else 21
    count, parity, delimiter = 3, 1, 1
    fixed = 1 + (width + count + parity) // 4
    return width, count, parity, fixed, delimiter, width + count + parity + fixed + delimiter


def budget(octets, seed_bits, *, gap=True):
    width, ctr, parity, fixed, delimiter, field = fields(octets)
    if not natural(seed_bits) or seed_bits <= 8 * octets or type(gap) is not bool:
        raise ValueError("abstract seed must include payload and head; specify gap")
    seed = seed_bits
    maximum = (seed - 1) // 4
    tail = 9 + (3 if gap else 0)
    base = seed + field + tail
    return seed, maximum, field, tail, base, base + maximum


def candidates(upper, residue):
    if not natural(upper) or not natural(residue) or residue > 7:
        raise ValueError("invalid abstract count or decoded residue")
    return tuple(range(residue, upper+1, 8))


@dataclass(frozen=True)
class Note:
    profile: str = "iso_fd_data"
    octets: int = 16
    seed_bits: int = 156
    dynamic_observed: Optional[int] = 10
    dynamic_coverage: Optional[bool] = True
    received_residue: Optional[int] = 2
    stated_crc_field_bits: Optional[int] = 28
    parity_report: Optional[bool] = True
    fixed_format_report: Optional[bool] = True
    crc_compare_report: Optional[bool] = True
    same_object: Optional[bool] = True


def audit(note):
    if note.profile != "iso_fd_data" or note.same_object is not True:
        return "outside_or_unlinked", (), None
    _, upper, expected, _, _, _ = budget(note.octets, note.seed_bits)
    states = []
    r = note.received_residue
    d = note.dynamic_observed
    if r is not None and (not natural(r) or r > 7):
        raise ValueError("bad decoded residue")
    if d is not None and not natural(d):
        raise ValueError("bad observed count")
    if note.stated_crc_field_bits is not None and not natural(note.stated_crc_field_bits):
        raise ValueError("bad field size")
    options = candidates(upper, r) if r is not None else None

    if d is not None and d > upper:
        states.append("outside_dynamic_bound")
    if options == ():
        states.append("residue_has_no_candidate")
    if r is None or d is None or note.dynamic_coverage is not True:
        states.append("residue_unproved")
    elif d % 8 != r:
        states.append("residue_mismatch")
    if note.stated_crc_field_bits is None:
        states.append("field_size_unproved")
    elif note.stated_crc_field_bits != expected:
        states.append("field_size_mismatch")
    for label in ("parity_report", "fixed_format_report", "crc_compare_report"):
        flag = getattr(note, label)
        if flag is False:
            states.append(label + "_mismatch")
        elif flag is not True:
            states.append(label + "_unproved")
    if any("mismatch" in x or x in ("outside_dynamic_bound", "residue_has_no_candidate")
           for x in states):
        mark = "inconsistent_summary"
    elif states:
        mark = "insufficient_summary"
    else:
        mark = "summary_consistent_only"
    return mark, tuple(states), options


def check():
    n = Note()
    good = "summary_consistent_only"
    bad = "inconsistent_summary"
    unk = "insufficient_summary"
    tests = [
        (fields(0), (17, 3, 1, 6, 1, 28)),
        (fields(16), (17, 3, 1, 6, 1, 28)),
        (fields(20), (21, 3, 1, 7, 1, 33)),
        (fields(64), (21, 3, 1, 7, 1, 33)),
        (budget(16, 156), (156, 38, 28, 12, 196, 234)),
        (budget(20, 188), (188, 46, 33, 12, 233, 279)),
        (budget(16, 156, gap=False), (156, 38, 28, 9, 193, 231)),
        (candidates(38, 2), (2, 10, 18, 26, 34)),
        (candidates(0, 0), (0,)),
        (candidates(1, 2), ()),
        (audit(n), (good, (), (2, 10, 18, 26, 34))),
        (audit(replace(n, dynamic_observed=2))[0], good),
        (audit(replace(n, dynamic_observed=18))[0], good),
        (audit(replace(n, dynamic_observed=11)), (bad, ("residue_mismatch",), (2, 10, 18, 26, 34))),
        (audit(replace(n, dynamic_observed=42))[1], ("outside_dynamic_bound",)),
        (audit(replace(n, dynamic_coverage=False))[0], unk),
        (audit(replace(n, dynamic_coverage=False, dynamic_observed=11))[1], ("residue_unproved",)),
        (audit(replace(n, received_residue=None))[2], None),
        (audit(replace(n, parity_report=False))[1], ("parity_report_mismatch",)),
        (audit(replace(n, fixed_format_report=False))[1], ("fixed_format_report_mismatch",)),
        (audit(replace(n, crc_compare_report=False))[1], ("crc_compare_report_mismatch",)),
        (audit(replace(n, crc_compare_report=None))[0], unk),
        (audit(replace(n, stated_crc_field_bits=None))[1], ("field_size_unproved",)),
        (audit(replace(n, stated_crc_field_bits=27))[1], ("field_size_mismatch",)),
        (audit(replace(n, octets=20, seed_bits=188))[1], ("field_size_mismatch",)),
        (audit(replace(n, octets=20, seed_bits=188, stated_crc_field_bits=33))[0], good),
        (audit(replace(n, same_object=False)), ("outside_or_unlinked", (), None)),
        (audit(replace(n, profile="unspecified")), ("outside_or_unlinked", (), None)),
    ]
    for index, (got, want) in enumerate(tests, 1):
        assert got == want, (index, got, want)
    invalid = (
        lambda: fields(17), lambda: fields(19), lambda: fields(65),
        lambda: fields(True), lambda: budget(16, 128),
        lambda: candidates(2, 8), lambda: audit(replace(n, dynamic_observed=-1)),
    )
    for call in invalid:
        try:
            call()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid classroom input accepted")
    for upper in range(65):
        for remainder in range(8):
            expected = tuple(x for x in range(upper + 1) if x % 8 == remainder)
            assert candidates(upper, remainder) == expected
    print(f"PASS: {len(tests)+len(invalid)} fixed checks and 520 remainder pairs")
    print("16-byte and 20-byte classroom ledgers:", budget(16, 156), budget(20, 188))
    print("synthetic audit:", audit(n))


if __name__ == "__main__":
    check()
