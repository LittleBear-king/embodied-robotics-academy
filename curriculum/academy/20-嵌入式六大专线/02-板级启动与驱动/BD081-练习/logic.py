"""Single-step paper planning; adapters in tests store symbolic tuples only."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Intent:
    era: str
    deadline: int
    label: str

@dataclass(frozen=True)
class Snapshot:
    era: str
    ready: bool | None
    now: int


def evaluate(intent,snapshot):
    if (any(not isinstance(x,str) or not x for x in (intent.era,intent.label,snapshot.era))
            or any(type(x) is not int or x<0 for x in (intent.deadline,snapshot.now))
            or (snapshot.ready is not None and type(snapshot.ready) is not bool)):
        raise ValueError("invalid fictional input")
    if snapshot.era!=intent.era:
        return 'scope',None
    if snapshot.now>intent.deadline:
        return 'expired',None
    if snapshot.ready is None:
        return 'unknown',None
    if not snapshot.ready:
        return 'wait',None
    return 'planned',(intent.era,intent.label)


def relay(result,sink):
    reason,note=result
    if reason!='planned':
        return 'no-handoff'
    try:
        sink(note)
    except RuntimeError:
        return 'sink-error'
    return 'handed'
