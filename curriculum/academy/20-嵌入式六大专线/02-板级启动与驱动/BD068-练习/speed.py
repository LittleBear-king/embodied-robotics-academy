"""Offline examples: sorted fictional integer ticks on a shared, unfolded clock."""
from fractions import Fraction


def checked(edges, complete):
    edges = tuple(edges)
    if complete is not None and type(complete) is not bool:
        raise ValueError("invalid completeness witness")
    if any(type(t) is not int or type(d) is not int or d not in (-1, 1)
           for t, d in edges):
        raise ValueError("invalid event")
    if any(a[0] >= b[0] for a, b in zip(edges, edges[1:])):
        raise ValueError("events must have strictly increasing ticks")
    return edges


def fixed(edges, start, end, complete):
    edges = checked(edges, complete)
    if type(start) is not int or type(end) is not int or start >= end:
        raise ValueError("invalid observation window")
    if complete is not True:
        return None
    return Fraction(sum(d for t,d in edges if start < t <= end), end-start)


def reciprocal(edges, now, span, max_age, complete):
    edges = checked(edges, complete)
    if (any(type(x) is not int for x in (now, span, max_age))
            or span < 1 or max_age < 0):
        raise ValueError("invalid reciprocal contract")
    history = tuple(event for event in edges if event[0] <= now)
    tail = history[-span-1:]
    if len(tail) < span+1:
        return None,None,None
    first, last = tail[0][0], tail[-1][0]
    age, support = now-last, (first,last)
    if complete is not True or age > max_age or len({d for _,d in tail}) != 1:
        return None,age,support
    return Fraction(tail[-1][1]*span,last-first),age,support
