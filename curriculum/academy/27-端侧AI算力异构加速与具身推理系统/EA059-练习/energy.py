from fractions import Fraction
import numpy as np


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def area(times, power):
    need(len(times) == len(power) >= 2, "invalid lengths")
    need(all(a < b for a, b in zip(times, times[1:])), "non-increasing clock")
    need(all(np.isfinite(power)) and all(p >= 0 for p in power), "invalid power")
    return float(np.trapezoid(power, x=times))


def per_on_time(total, outcomes):
    count = outcomes.count("on-time")
    return total / count if count else None


def main():
    need(np.__version__ == "2.3.5", "pinned environment")
    times = [0, 1, 4, 6]
    mixed = [4, 8, 6, 4]
    idle = [2, 2, 3, 3]
    gross = area(times, mixed)
    base = area(times, idle)
    net = gross - base
    outcomes = ["on-time", "late", "failed", "on-time"]
    need((gross, base, net) == (37, Fraction(31, 2), Fraction(43, 2)),
         "independent hand witness")
    need(per_on_time(gross, outcomes) == Fraction(37, 2), "gross/ontime")
    need(per_on_time(net, outcomes) == Fraction(43, 4), "net/ontime")
    need(gross / len(outcomes) == Fraction(37, 4), "wrong denominator control")
    need(area([0, 4, 6], [4, 6, 4]) == 30, "decimation control")
    need(area([0, 0.5, 1, 4, 6], [4, 6, 8, 6, 4]) == 37, "collinear control")
    need(per_on_time(gross, ["late", "failed"]) is None, "no on-time denominator")
    try:
        area([0, 1, 1, 6], mixed)
    except RuntimeError as error:
        need(str(error) == "non-increasing clock", "wrong rejection")
    else:
        raise RuntimeError("duplicate timestamp was not rejected")
    print("synthetic J: mixed=37 idle=15.5 excess-system=21.5")
    print("2 on time / 4 attempted: gross=18.5 excess=10.75 J per on-time result")
    print("all attempts denominator control: 9.25 J/attempt is not J/on-time")
    print("sampling control: omit peak=30 J; subdivide same line=37 J")
    print("zero on-time undefined; duplicate timestamp rejected")
    print("actual NumPy trapezoid; no sampled hardware or per-device rail")


if __name__ == "__main__":
    main()
