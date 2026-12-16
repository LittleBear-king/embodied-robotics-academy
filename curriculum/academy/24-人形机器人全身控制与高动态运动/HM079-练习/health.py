"""Offline synthetic fresh-window review, not a release command."""
from dataclasses import dataclass, replace
import numpy as np

@dataclass(frozen=True)
class Row:
    tick: int
    epoch: int = 2
    upright: bool = True
    support: bool = True
    angle_age: int = 0
    encoder_ok: bool = True
    joint_mask: int = 3
    thermal_headroom: int = 2

ROWS = tuple(Row(i) for i in range(6))
BASELINES = {
    "clean": ROWS,
    "encoder_persistent": (ROWS[0], *(replace(x, encoder_ok=False) for x in ROWS[1:])),
    "contact_flicker": (*ROWS[:2], replace(ROWS[2], support=False), *ROWS[3:]),
    "stale_middle": (*ROWS[:2], replace(ROWS[2], angle_age=2), *ROWS[3:]),
    "old_epoch": (ROWS[0], *(replace(x, epoch=1) for x in ROWS[1:])),
    "thermal_low": (ROWS[0], *(replace(x, thermal_headroom=1) for x in ROWS[1:])),
    "joint_missing": (ROWS[0], *(replace(x, joint_mask=1) for x in ROWS[1:])),
    "post_certificate_fault": (*ROWS[:-1], replace(ROWS[-1], encoder_ok=False)),
}
EXPECTED = {
    "clean": ((3, 4, 5), True, ()),
    "encoder_persistent": ((), False, ("encoder",)),
    "contact_flicker": ((5,), True, ("support",)),
    "stale_middle": ((5,), True, ("age",)),
    "old_epoch": ((), False, ("epoch",)),
    "thermal_low": ((), False, ("thermal",)),
    "joint_missing": ((), False, ("joints",)),
    "post_certificate_fault": ((3, 4), False, ("encoder",)),
}
WIDTH = 3
RESET_TICK = 1
LABELS = ("epoch", "upright", "support", "age", "encoder", "joints", "thermal")

def check(cond, message):
    if not cond:
        raise RuntimeError(message)

def validate(rows):
    if [row.tick for row in rows] != list(range(6)):
        raise ValueError("missing, reordered or duplicate sample")
    for row in rows:
        if row.angle_age < 0:
            raise ValueError("negative age invalid")
        if any(type(value) is not bool for value in (row.upright, row.support, row.encoder_ok)):
            raise ValueError("flags must be booleans")

def reference(rows):
    good = 0
    candidate_ticks = []
    seen = set()
    for x in rows:
        if x.tick < RESET_TICK:
            continue
        marks = []
        if x.epoch != 2:
            marks.append("epoch")
        if not x.upright:
            marks.append("upright")
        if not x.support:
            marks.append("support")
        if x.angle_age > 1:
            marks.append("age")
        if not x.encoder_ok:
            marks.append("encoder")
        if x.joint_mask & 3 != 3:
            marks.append("joints")
        if x.thermal_headroom < 2:
            marks.append("thermal")
        seen.update(marks)
        good = 0 if marks else good + 1
        if good >= WIDTH:
            candidate_ticks.append(x.tick)
    return tuple(candidate_ticks), good >= WIDTH, tuple(x for x in LABELS if x in seen)

def array_route(rows):
    arr = np.array([(x.tick, x.epoch, x.upright, x.support, x.angle_age,
                     x.encoder_ok, x.joint_mask, x.thermal_headroom) for x in rows])
    active = arr[arr[:, 0] >= RESET_TICK]
    checks = np.column_stack((active[:, 1] == 2, active[:, 2] == 1,
                              active[:, 3] == 1, active[:, 4] <= 1,
                              active[:, 5] == 1, (active[:, 6] & 3) == 3,
                              active[:, 7] >= 2))
    tally = np.convolve(np.all(checks, axis=1).astype(int), np.ones(WIDTH, dtype=int), mode="valid")
    end_ticks = active[WIDTH-1:, 0]
    candidates = tuple(int(x) for x in end_ticks[tally == WIDTH])
    failed = tuple(label for label, col in zip(LABELS, checks.T, strict=True) if not np.all(col))
    return candidates, bool(tally[-1] == WIDTH), failed

def main():
    for case, rows in BASELINES.items():
        validate(rows)
        ref, arr = reference(rows), array_route(rows)
        check(ref == arr == EXPECTED[case], case)
        times, final, failed = arr
        print(f"{case} qualified_ticks={','.join(map(str,times)) or '-'} final={str(final).lower()} blocked={','.join(failed) or '-'}")
    for bad in (ROWS[:-1], (replace(ROWS[0], angle_age=-1), *ROWS[1:])):
        try:
            validate(bad)
        except ValueError:
            continue
        raise RuntimeError("invalid input accepted")
    print("checks=fresh_epoch,consecutive_window,still_upright_encoder_false,revocation,complete_grid")

if __name__ == "__main__":
    main()
