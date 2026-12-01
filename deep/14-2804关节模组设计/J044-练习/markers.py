"""Synthetic mechanical marks and bidirectional closure audit; no device I/O."""
from dataclasses import dataclass, replace


MOD=4096
FIXTURE_SESSION="paper-mark-run"


@dataclass(frozen=True)
class Mark:
    seq: int
    label: str
    expected_ticks: int
    raw_count: int
    observed_direction_from_prior: int
    session: str = FIXTURE_SESSION


@dataclass(frozen=True)
class Mapping:
    raw_at_zero: int
    polarity: int


def signed_nearest(k):
    r = k % MOD
    if r == MOD//2:
        raise ValueError("half-turn cannot determine branch")
    return r-MOD if r>MOD//2 else r


def make():
    q=(0,200,520,200,0,-180,-470,-180,0)
    names=("zero","plus_200","plus_520","plus_200","zero","minus_180","minus_470","minus_180","zero")
    def direction(i):
        return 0 if not i else (1 if q[i]>q[i-1] else -1)
    return tuple(Mark(i,n,q[i],(123-q[i])%MOD,direction(i)) for i,n in enumerate(names))


def infer_zero_and_polarity(zero,plus,minus):
    if any(r.session!=FIXTURE_SESSION or not (0<=r.raw_count<MOD) for r in (zero,plus,minus)):
        raise ValueError("mark identity or modulo violates exercise scope")
    if not (zero.expected_ticks==0 and 0<plus.expected_ticks<MOD//2
            and -MOD//2<minus.expected_ticks<0):
        raise ValueError("need marked zero and distinct signed witnesses")
    hits=[s for s in (-1,1)
          if all((zero.raw_count+s*m.expected_ticks)%MOD==m.raw_count for m in (plus,minus))]
    if len(hits)!=1:
        raise ValueError("witnesses do not identify a common sign")
    return Mapping(zero.raw_count,hits[0])


def audit(records,mapping,max_step=800,tolerance=1):
    if (not records or not 0<max_step<MOD//2 or tolerance<0
        or mapping.polarity not in (-1,1) or not 0<=mapping.raw_at_zero<MOD):
        raise ValueError("invalid marked scenario")
    previous=None
    pos_bad,direction_bad,counts=[],[],{}
    for i,mark in enumerate(records):
        if (mark.session!=FIXTURE_SESSION or mark.seq!=i
            or abs(mark.expected_ticks)>=MOD//2 or not 0<=mark.raw_count<MOD):
            raise ValueError("session, ordinal or predeclared marked range mismatch")
        q=mapping.polarity*signed_nearest(mark.raw_count-mapping.raw_at_zero)
        if abs(q-mark.expected_ticks)>tolerance:
            pos_bad.append((i,q-mark.expected_ticks))
        counts.setdefault(mark.label,[]).append(q)
        if previous is not None:
            d=mapping.polarity*signed_nearest(mark.raw_count-previous)
            if abs(d)>max_step:
                raise ValueError("unproven trace transition")
            signed=(d>0)-(d<0)
            if signed!=mark.observed_direction_from_prior:
                direction_bad.append(i)
        previous=mark.raw_count
    spreads={k:max(v)-min(v) for k,v in counts.items()}
    residue=signed_nearest(records[-1].raw_count-records[0].raw_count)
    return {"position_misses":pos_bad,"direction_misses":direction_bad,
            "marked_spreads_ticks":spreads,"endpoint_raw_residue_ticks":residue}


if __name__=="__main__":
    s=make()
    print("COURSE SYNTHETIC ONLY")
    m=infer_zero_and_polarity(s[0],s[1],s[5])
    print("map",m,audit(s,m))
    print("wrong sign",audit(s,replace(m,polarity=1)))
    print("wrong proposed zero",audit(s,replace(m,raw_at_zero=127)))
