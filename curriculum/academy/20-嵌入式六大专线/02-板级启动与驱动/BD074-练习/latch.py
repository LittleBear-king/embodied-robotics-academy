"""Synthetic ordered log only: no time source, file reads or device handles."""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    epoch: str
    seq: int
    error: bool
    display_tick: int


def collect(epoch,capacity,events):
    if not isinstance(epoch,str) or not epoch or type(capacity) is not int or capacity<0:
        raise ValueError("invalid fixture scope/capacity")
    tail=deque(maxlen=capacity)
    first=None
    seen={}
    last=-1
    for e in events:
        if not isinstance(e,Event) or not isinstance(e.epoch,str) or not e.epoch:
            raise ValueError("invalid fixture event")
        if e.epoch!=epoch:
            continue
        if (type(e.seq) is not int or e.seq<0 or type(e.error) is not bool
                or type(e.display_tick) is not int):
            raise ValueError("invalid fixture field")
        if e.seq in seen:
            if e!=seen[e.seq]:
                raise ValueError("conflicting repeated identity")
            continue
        if e.seq<=last:
            raise ValueError("unresolved new-event order")
        last=e.seq
        seen[e.seq]=e
        if first is None and e.error:
            first=e
        tail.append(e)
    return first,tuple(tail),len(seen)-len(tail),len(seen)
