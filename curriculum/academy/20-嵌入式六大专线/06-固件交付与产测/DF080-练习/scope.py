"""Pure paper fixture-scope analysis. Never isolates or releases items."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Alternative:
    path: str | None
    ticks: tuple[int, int] | None


@dataclass(frozen=True)
class Row:
    key: str
    alternatives: tuple[Alternative, ...]
    observed_symptom: bool


def label(s):
    return type(s) is str and bool(s) and s.strip() == s


def bounds(ticks, strict):
    return (type(ticks) is tuple and len(ticks) == 2
            and all(type(t) is int for t in ticks)
            and (ticks[0] < ticks[1] if strict else ticks[0] <= ticks[1]))


def validate(suspect, window):
    if not label(suspect) or not bounds(window, strict=True):
        raise ValueError("invalid suspect path or half-open window")


def classify(alternatives, suspect, window):
    validate(suspect, window)
    if not alternatives:
        raise ValueError("need an alternative; use explicit None for unknown")
    first, last = window
    possible, certain = False, True
    for alt in alternatives:
        if (not isinstance(alt, Alternative)
                or (alt.path is not None and not label(alt.path))
                or (alt.ticks is not None and not bounds(alt.ticks, strict=False))):
            raise ValueError("invalid alternative")
        if alt.ticks is None:
            time_possible, time_certain = True, False
        else:
            lo, hi = alt.ticks
            time_possible = lo < last and hi >= first
            time_certain = lo >= first and hi < last
        path_possible = alt.path is None or alt.path == suspect
        path_certain = alt.path == suspect
        possible |= time_possible and path_possible
        certain &= time_certain and path_certain
    return "in_scope" if certain else "possible_scope" if possible else "out_of_scope"


def review_table(rows, suspect, window):
    validate(suspect, window)
    output = {}
    for r in rows:
        if (not isinstance(r, Row) or not label(r.key) or r.key in output
                or type(r.observed_symptom) is not bool):
            raise ValueError("invalid or non-unique row identity")
        output[r.key] = (classify(r.alternatives, suspect, window), r.observed_symptom)
    return tuple((k, *output[k]) for k in sorted(output))
