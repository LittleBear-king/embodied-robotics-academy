"""Pure paper decisions. Eligible does not mean submitted or executed."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Request:
    id: str
    era: str
    deadline: int


def validate(era,state,now,n):
    if not isinstance(era,str) or not era or state not in {'off','warming','ready'}:
        raise ValueError("invalid fictional domain scope")
    if any(type(x) is not int or x<0 for x in (now,n)):
        raise ValueError("invalid fictional budget")


def obstruction(row,era,now):
    if (not isinstance(row,Request) or
        any(not isinstance(x,str) or not x for x in (row.id,row.era)) or
        type(row.deadline) is not int or row.deadline<0):
        raise ValueError("invalid request fixture")
    if row.era!=era:
        return 'stale'
    if now>row.deadline:
        return 'expired'
    return None


def admit(row,era,state,strategy,now,free):
    validate(era,state,now,free)
    if strategy not in {'deny','defer'}:
        raise ValueError("unknown exercise policy")
    stopped=obstruction(row,era,now)
    if stopped:
        return stopped
    if state=='ready':
        return 'eligible'
    if strategy=='deny':
        return 'denied'
    return 'queued' if free else 'full'


def reconsider(rows,era,state,now,quota):
    validate(era,state,now,quota)
    changes,waiting,seen=[],[],set()
    for row in rows:
        stopped=obstruction(row,era,now)
        if row.id in seen:
            raise ValueError("ambiguous queue identity")
        seen.add(row.id)
        if stopped:
            changes.append((row.id,stopped))
        elif state=='ready' and quota:
            changes.append((row.id,'eligible'))
            quota-=1
        else:
            waiting.append(row)
    return tuple(changes),tuple(waiting)
