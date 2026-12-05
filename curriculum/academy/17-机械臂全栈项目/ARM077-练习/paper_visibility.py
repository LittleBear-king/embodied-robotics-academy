from dataclasses import dataclass
from fractions import Fraction as F

@dataclass(frozen=True)
class Roll:
    success: bool
    ticks: int
    route: tuple[str, ...]

@dataclass(frozen=True)
class PaperWorld:
    after_first_wait: bool
    after_view: bool

def clearance(centre, mesh):
    if len(mesh) < 2 or mesh[0] != 0 or mesh[-1] != 12:
        raise ValueError('incomplete paper mesh')
    if any(y <= x for x, y in zip(mesh, mesh[1:])):
        raise ValueError('unsorted paper mesh')
    samples = [abs(F(t) - centre)-1 for t in mesh]
    lower = min(min(a,b) - (F(y)-F(x))/2
                for x,y,a,b in zip(mesh,mesh[1:],samples,samples[1:]))
    return ('counterexample' if min(samples) <= 0 else
            'proved' if lower > 0 else 'unproved', lower)

def options(wait_gate, outward_gate, view_gate, return_gate):
    wait = wait_gate == 'proved'
    view = (outward_gate, view_gate, return_gate) == ('proved',)*3
    return tuple(p for p, ok in zip(('wait','view','wait_then_view'),
                                   (wait,view,wait and view)) if ok)

def paper_roll(policy, world, allowed):
    if policy not in allowed:
        return None
    if policy in ('wait', 'wait_then_view'):
        if world.after_first_wait:
            return Roll(True, 1+2, ('review', 'finish'))
        if policy == 'wait':
            return Roll(False, 1+6+1, ('review','hold', 'end'))
    if policy in ('view','wait_then_view'):
        prefix = ('review',) if policy == 'wait_then_view' else ()
        suffix = ('out','settle','read','back','finish')
        prefix_cost = len(prefix)
        if world.after_view:
            return Roll(True, prefix_cost+1+1+1+1+1, prefix+suffix)
        return Roll(False, prefix_cost+1+1+1+1+6,
                    prefix+suffix[:-1]+('end',))
    raise ValueError('unknown classroom policy')

def summarize(rolls, deadline):
    if not rolls or any(x is None for x in rolls):
        raise ValueError('inadmissible or absent scenario')
    n = len(rolls)
    n_ok = sum(r.success for r in rolls)
    n_due = sum(r.success and r.ticks <= deadline for r in rolls)
    total = sum(r.ticks for r in rolls)
    ordered = sorted(r.ticks for r in rolls)
    return (n_ok, n_due, F(total,n), F(total,n_ok) if n_ok else None,
            ordered[(9*n+9)//10-1])
