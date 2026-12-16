import numpy as np


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def inspect(target, start, stride, rows, received):
    upper = start + stride * len(rows)
    if not start <= target < upper:
        return "OUTSIDE", None
    index, remainder = divmod(target - start, stride)
    if remainder:
        return "OFF_GRID", None
    if target < received:
        return "EXPIRED", None
    return "ELIGIBLE_IN_FIXTURE", int(rows[index])


def main():
    need(np.__version__ == "2.3.5", "pinned environment")
    values = np.array([101, 202, 303], dtype=np.int32)
    start, stride, source, received = 11, 2, 9, 12
    grid = start + stride * np.arange(values.size, dtype=np.int64)
    need(grid.tolist() == [11, 13, 15], "paper grid")
    offset = int(np.searchsorted(grid, received, side="left"))
    need(offset == 1 and values[offset:].tolist() == [202, 303], "paper suffix")
    expected = {
        10: ("OUTSIDE", None), 11: ("EXPIRED", None),
        12: ("OFF_GRID", None), 13: ("ELIGIBLE_IN_FIXTURE", 202),
        15: ("ELIGIBLE_IN_FIXTURE", 303), 16: ("OFF_GRID", None),
        17: ("OUTSIDE", None),
    }
    got = {step: inspect(step, start, stride, values, received) for step in expected}
    need(got == expected, "paper witness")
    need(inspect(13, start, stride, values, 13) == ("ELIGIBLE_IN_FIXTURE", 202),
         "receive equality")
    need(inspect(13, start, stride, values, 14) == ("EXPIRED", None),
         "late boundary")
    need(inspect(13, start + 2, stride, values, received) == ("ELIGIBLE_IN_FIXTURE", 101),
         "wrong shifted mapping negative control")
    print(f"synthetic source={source} received={received} grid={grid.tolist()} interval=[11,17)")
    for step, (state, token) in got.items():
        print(f"{step} {state}" + (f" token={token}" if token is not None else ""))
    print("receive=13 exact permits token 202; receive=14 makes step 13 expired")
    print("wrong shift: target 13 gets token 101, not 202")
    print("actual NumPy arrays; harmless offline tokens, no physical time or actuation")


if __name__ == "__main__":
    main()
