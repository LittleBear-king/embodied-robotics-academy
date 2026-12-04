"""Offline two-role worksheet. No real connectors, values, or I/O."""
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Evidence:
    bound: bool | None
    wiring_cross: bool | None
    config_cross: bool | None
    ready: bool | None
    symptom: str | None


def forecast(wiring_cross,config_cross,ready):
    if not ready:
        return 'silent'
    return 'reversed' if wiring_cross != config_cross else 'ordered'


def assess(e):
    given=(e.wiring_cross,e.config_cross,e.ready)
    if (any(v is not None and type(v) is not bool for v in (e.bound,*given))
            or e.symptom not in {None,'ordered','reversed','silent'}):
        raise ValueError("bad synthetic evidence")
    if e.bound is not True:
        return 'unbound',()
    worlds=tuple(world for world in product((False,True),repeat=3)
                 if all(v is None or v is w for v,w in zip(given,world))
                 and (e.symptom is None or e.symptom==forecast(*world)))
    status='conflict' if not worlds else 'one-in-model' if len(worlds)==1 else 'ambiguous'
    return status,worlds
