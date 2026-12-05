from dataclasses import dataclass, replace

Key = tuple[str,str,str]  # namespace, task, stage instance

@dataclass(frozen=True)
class Paper:
    ledger: tuple[tuple[Key,str,str],...] = ()
    permits: frozenset[Key] = frozenset()
    world: tuple[tuple[Key,str],...] = ()

def step(state, event, key=None, payload=None, proof=False):
    # No I/O: the separate immutable tuple models a paper effect.
    if event == 'reboot':
        return replace(state, permits=frozenset()), 'reloaded'
    if (not isinstance(key,tuple) or len(key) != 3 or any(
         not isinstance(part,str) or not part.strip() for part in key)
         or not isinstance(payload,str) or not payload.strip()):
        return state,'invalid'
    found = next(((p,s) for k,p,s in state.ledger if k==key),None)
    if found is not None and found[0] != payload:
        return state,'conflict'
    status = found[1] if found else None
    if event == 'request':
        if status == 'D':
            return state,'historical_done'
        if status == 'P':
            return state,'waiting'
        return replace(state, ledger=tuple(sorted(state.ledger+((key,payload,'P'),))),
                       permits=state.permits|{key}),'reserved'
    if event == 'effect':
        if status != 'P' or key not in state.permits:
            return state,'held'
        return replace(state, permits=state.permits-{key},
                       world=tuple(sorted(state.world+((key,payload),)))),'paper_effect'
    if event == 'verify':
        if status == 'D':
            return state,'historical_done'
        if status != 'P' or proof is not True or state.world.count((key,payload)) != 1:
            return state,'held'
        return replace(state,ledger=tuple((k,p,'D' if key==k else s)
                                         for k,p,s in state.ledger)),'verified_done'
    return state,'invalid'

def replay_view(state):
    """Projection observable from the persistent ledger alone."""
    return state.ledger
