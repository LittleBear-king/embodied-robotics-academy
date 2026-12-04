"""Synthetic semantic comparison, no register, HAL, interrupt or device access."""
from dataclasses import dataclass

Phases={'admitted':0,'arrived':1,'complete':2}
Keys=('owner','clock','scope','semantics')

@dataclass(frozen=True)
class Witness:
    path: str
    session: str
    phase: str | None
    proofs: tuple


def compare(w,session):
    if (w.path not in {'toy-low','toy-hal'}
            or any(not isinstance(x,str) or not x for x in (w.session,session))
            or (w.phase is not None and w.phase not in Phases)
            or not isinstance(w.proofs,tuple) or len(w.proofs)!=len(Keys)
            or any(v is not None and type(v) is not bool for v in w.proofs)):
        raise ValueError("not a fictional dependency record")
    if w.session!=session:
        return 'unmatched',(),()
    rows=list(zip(Keys,w.proofs))
    rows.append(('milestone',None if w.phase is None else Phases[w.phase]>=2))
    failed=tuple(k for k,v in rows if v is False)
    missing=tuple(k for k,v in rows if v is None)
    return 'incompatible' if failed else 'unproven' if missing else 'eligible',failed,missing
