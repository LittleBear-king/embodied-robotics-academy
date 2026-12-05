from dataclasses import dataclass

# Paper domain = (scene+era, normalized timebase+revision, channel).
Domain = tuple[str, str, str]

@dataclass(frozen=True)
class Obs:
    domain: Domain
    span: tuple[int, int] | None
    received: int

@dataclass(frozen=True)
class Execution:
    domain: Domain
    identity: str
    stage: str
    bounds: tuple[int, int, int, int] | None = None

@dataclass(frozen=True)
class Outcome:
    reason: str
    identity: str | None = None
    possible: tuple[str, ...] = ()

def ints(value, count):
    return (isinstance(value, tuple) and len(value) == count
            and all(type(x) is int for x in value))

def pair(obs, cards, coverage):
    if obs.span is None:
        return Outcome('capture_unknown')
    if not ints(obs.span, 2) or obs.span[0] > obs.span[1]:
        return Outcome('capture_invalid')
    if coverage is not True:
        return Outcome('coverage_incomplete' if coverage is False else 'coverage_unknown')
    u, v = obs.span
    active = {}
    for x in cards:
        if x.domain != obs.domain:
            continue
        if x.stage in ('sent', 'accepted', 'result'):
            continue
        if x.stage != 'effective' or not x.identity or not ints(x.bounds, 4):
            return Outcome('execution_invalid')
        a, b, c, d = x.bounds
        if not a <= b < c <= d:
            return Outcome('execution_invalid')
        active.setdefault(x.identity, set()).add(x.bounds)
    if any(len(w) > 1 for w in active.values()):
        return Outcome('execution_conflict')
    possible, certain = [], []
    for id_, options in sorted(active.items()):
        a, b, c, d = next(iter(options))
        if a <= v and u < d:
            possible.append(id_)
        if b <= u and v < c:
            certain.append(id_)
    ids = tuple(possible)
    if not ids:
        return Outcome('no_possible')
    if len(ids) > 1:
        return Outcome('competing_possible', possible=ids)
    if not certain:
        return Outcome('coverage_not_certain', possible=ids)
    return Outcome('paired', ids[0], ids)
