from dataclasses import dataclass

ROLES = ('observer','teacher','auto','supervisor','resetter')

@dataclass(frozen=True)
class State:
    mode: str = 'O'
    epoch: int = 0

@dataclass(frozen=True)
class Card:
    kind: str
    role: str
    epoch: int
    evidence: bool = False

def decide(state, card):
    """Pure admission verdict only; no actual execution or device output."""
    mode, e = state.mode, state.epoch
    if card.role not in ROLES:
        return state, 'denied'
    if card.kind == 'read':
        return state, 'observed'
    if card.kind == 'fault':
        if card.role != 'supervisor':
            return state, 'denied'
        return (state, 'already_latched') if mode == 'F' else (State('F',e+1),'changed')
    if type(card.epoch) is not int or card.epoch != e:
        return state,'denied'
    if card.kind == 'candidate':
        owner = {'A':'auto','T':'teacher'}.get(mode)
        return state, 'paper_admitted' if owner == card.role else 'denied'
    if card.evidence is not True:
        return state,'denied'
    if card.role == 'supervisor':
        if card.kind == 'grant_teacher' and mode == 'O':
            return State('T',e+1),'changed'
        if card.kind == 'grant_auto' and mode == 'O':
            return State('A',e+1),'changed'
        if card.kind == 'release' and mode in ('T','A'):
            return State('O',e+1),'changed'
    if card.role == 'resetter' and card.kind == 'reset' and mode == 'F':
        return State('O',e+1),'changed'
    return state,'denied'
