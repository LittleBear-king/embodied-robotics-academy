"""Authored single-server integer queue. No clocks, requests, or OS access."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Row:
    key: str
    at: int
    service: int


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def fifo(rows):
    need(len({row.key for row in rows}) == len(rows), "duplicate job")
    outcome = []
    last = 0
    for row in sorted(rows, key=lambda r: (r.at, r.key)):
        need(type(row.at) is int and row.at >= 0, "arrival")
        need(type(row.service) is int and row.service > 0, "service")
        start = max(last, row.at)
        last = start + row.service
        outcome.append((row.key, row.at, start, last))
    return outcome


def summarize(rows, left, right, cutoff, threshold):
    need(left < right and cutoff >= right, "observation range")
    result = fifo(rows)
    cohort = [(done - offered, done) for _, offered, _, done in result if left <= offered < right]
    completions = sum(left <= done < right for _, _, _, done in result)
    observed = sorted(latency for latency, done in cohort if done <= cutoff)
    n = len(observed)
    p90 = observed[(9 * n + 9) // 10 - 1] if n else None
    return (Fraction(completions, right - left), len(cohort), n,
            p90, sum(latency > threshold for latency in observed))


def main():
    smooth = [Row(f"{i:02d}", i, 1) for i in range(8)]
    burst = [Row(f"{i:02d}", 0, 1) for i in range(8)]
    smooth_expected = (Fraction(8, 10), 8, 8, 1, 0)
    burst_expected = (Fraction(8, 10), 8, 8, 8, 4)
    need(summarize(smooth, 0, 10, 10, 4) == smooth_expected, "smooth witness")
    need(summarize(burst, 0, 10, 10, 4) == burst_expected, "burst witness")
    need(summarize(burst[::-1], 0, 10, 10, 4) == burst_expected, "stable tie")
    need(summarize(burst, 0, 5, 5, 4) == (Fraction(4, 5), 8, 5, 5, 1),
         "right end and censoring")
    need(summarize([Row("late", 4, 5)], 0, 5, 5, 4) ==
         (Fraction(0), 1, 0, None, 0), "empty observed cohort")
    for rows, reason in [
        (smooth + [smooth[0]], "duplicate job"),
        ([Row("bad", 0, 0)], "service"),
    ]:
        try:
            fifo(rows)
        except ValueError as error:
            need(str(error) == reason, "wrong error")
        else:
            raise RuntimeError("negative fixture passed")
    print("same toy throughput=8/10; smooth observed P90=1, burst observed P90=8")
    print("threshold >4 counts: smooth 0/8, burst 4/8")
    print("short window: 4 completions/5 ticks, 5 observed/8 cohort by horizon; P90=5")
    print("empty observed P90 undefined; stable ties, duplicate and bad-service checks passed")
    print("integer paper FIFO only; no device, wall clock, real benchmark or network")


if __name__ == "__main__":
    main()
