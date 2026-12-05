from dataclasses import dataclass

@dataclass(frozen=True)
class Fact:
    kind: str
    phase: str
    clock: str
    lo: int
    hi: int
    received: int
    warranted: bool = True

@dataclass(frozen=True)
class Findings:
    sensor_at_cut: bool
    sensor_followup: tuple[str,...]
    action_at_cut: str
    action_at_review: str

def review(cards, phase='lesson-step', clock='paper-era', deadline=4, cut=5, horizon=8):
    if any(type(n) is not int for n in (deadline,cut,horizon)) or not 0 <= deadline <= cut <= horizon:
        raise ValueError('invalid ordered classroom clocks')
    observed = set()
    future = set()
    early_actions, all_actions = set(), set()
    for c in cards:
        if (c.phase != phase or c.clock != clock or c.warranted is not True
            or c.kind not in ('sensor','completion')
            or any(type(n) is not int for n in (c.lo,c.hi,c.received))
            or not 0 <= c.lo <= c.hi <= c.received <= horizon):
            continue
        window = (c.lo,c.hi)
        if c.kind == 'completion':
            all_actions.add(window)
            if c.received <= cut:
                early_actions.add(window)
        elif c.received <= cut:
            observed.add(window)
        elif c.hi <= cut:
            future.add('precut_acquisition_received_later')
        elif c.lo > cut:
            future.add('later_acquisition')
        else:
            future.add('crosses_sensor_cut')
    def timing(windows):
        if len(windows) > 1:
            return 'conflicting_completion'
        if not windows:
            return 'completion_unknown'
        lo,hi = next(iter(windows))
        if hi <= deadline:
            return 'proved_on_time'
        if lo > deadline:
            return 'proved_late'
        return 'crosses_action_deadline'
    return Findings(bool(observed),tuple(sorted(future)),timing(early_actions),timing(all_actions))
