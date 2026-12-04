"""Pure classroom sampling and state confirmation, no I/O."""


def high_ticks(start, end, period):
    if not all(type(x) is int for x in (start, end, period)) or not 0 <= start <= end or period <= 0:
        raise ValueError("invalid paper pulse")
    first = ((start + period - 1)//period)*period
    return tuple(range(first, end, period))


def transitions(samples, votes):
    if type(votes) is not int or votes <= 0:
        raise ValueError("positive threshold required")
    state, count = 0, 0
    result = []
    for tick, sample in enumerate(samples):
        if sample is not None and (type(sample) is not int or sample not in (0, 1)):
            raise ValueError("expected paper states 0, 1 or missing")
        if sample is None or sample == state:
            count = 0
        else:
            count += 1
            if count == votes:
                state, count = sample, 0
                result.append((tick, state))
    return tuple(result)
