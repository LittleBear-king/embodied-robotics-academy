"""Paper-only classification and labels, never executes an action."""
from dataclasses import dataclass

WORDS={
    ('V1','admission','BUSY'): 'contention',
    ('V1','result','LATE'): 'no-result',
    ('V1','validation','WRONG'): 'configuration',
    ('V1','termination','BUSY'): 'stop-unsure',
}

@dataclass(frozen=True)
class Evidence:
    key: tuple
    effect: str
    fresh: bool
    replay_proven: bool
    remaining: int
    attempts: int


def decide(e):
    if (not isinstance(e.key,tuple) or len(e.key)!=3
            or any(not isinstance(token,str) or not token for token in e.key)
            or e.effect not in {'none','applied','unknown'}
            or any(type(x) is not bool for x in (e.fresh,e.replay_proven))
            or any(type(x) is not int or x<0 for x in (e.remaining,e.attempts))):
        raise ValueError("invalid fictional evidence")
    label=WORDS.get(e.key,'unknown')
    fixed={'unknown':'review','configuration':'correct-input','stop-unsure':'keep-isolated'}
    if label in fixed:
        action=fixed[label]
    elif e.effect=='applied':
        action='reconcile'
    elif e.fresh and (e.effect=='none' or e.replay_proven):
        action='eligible-once' if e.remaining>=2 and e.attempts>0 else 'return-bounded'
    else:
        action='verify-state'
    return label,action,e.key
