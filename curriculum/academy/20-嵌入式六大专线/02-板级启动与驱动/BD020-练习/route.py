"""Review fixed classroom tuples only; never open external objects."""

STAGES = ("entry", "data", "construct", "main", "archive")


def layout(design):
    capacity, file_span, load, data, bss, retain = design
    spans = file_span, load, data, bss, retain
    if not all(0 <= start < end for start, end in spans):
        return False
    if file_span[1] > capacity:
        return False
    if len({end - start for start, end in spans[:3]}) != 1:
        return False
    return data[1] <= bss[0] and bss[1] <= retain[0]


def outcome(design, run, cards):
    times = {stage: set() for stage in STAGES}
    for scope, stage, tick in cards:
        if scope != run:
            continue
        if stage not in times or type(tick) is not int or tick < 0:
            raise ValueError("card outside classroom contract")
        times[stage].add(tick)
    prefix, previous = 0, -1
    for stage in STAGES:
        choices = times[stage]
        if len(choices) != 1:
            break
        current, = choices
        if current <= previous:
            break
        prefix, previous = prefix + 1, current
    isolated = tuple(stage for stage in STAGES[prefix+1:] if len(times[stage]) == 1)
    return prefix == len(STAGES) and layout(design), prefix, isolated
