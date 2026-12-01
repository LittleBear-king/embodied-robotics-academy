"""Offline comparison of fictional observers, no control or device interface."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Slice:
    instant: int
    reference_current: int
    requested_value: int


def offline_replay(trace, *, independent_evidence=True, sample_step=10):
    if type(sample_step) is not int or sample_step <= 0:
        raise ValueError("invalid paper sampling period")
    if not trace or tuple(row.instant for row in trace) != tuple(range(len(trace))):
        raise ValueError("paper trace must have a complete unit grid")
    target_limit, diagnostic_limit = 5, 8
    observed, soft_cap = [], []
    hard_first = None
    sticky = []
    for row in trace:
        if row.instant % sample_step == 0:
            observed.append((row.instant, row.reference_current))
            soft_cap.append((row.instant, min(target_limit, max(-target_limit, row.requested_value))))
        if independent_evidence:
            if abs(row.reference_current) > diagnostic_limit and hard_first is None:
                hard_first = row.instant
            sticky.append(hard_first is not None)
    return {'observed': observed, 'bounded_paper_requests': soft_cap,
            'independent_path': "modeled" if independent_evidence else "unverified",
            'first_comparison': hard_first if independent_evidence else None,
            'sticky_paper_flags': sticky if independent_evidence else None}


def demo():
    return tuple(Slice(t, 10 if 3 <= t < 6 else 2, 12 if t == 0 else -12) for t in range(12))


if __name__ == '__main__':
    print('PAPER MODEL ONLY. No commands.')
    print(offline_replay(demo()))
    print(offline_replay(demo(), independent_evidence=False))
