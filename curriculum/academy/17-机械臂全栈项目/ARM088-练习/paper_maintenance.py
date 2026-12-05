from dataclasses import dataclass
from fractions import Fraction as Q

@dataclass(frozen=True)
class Round:
    week: str
    config: str
    key: str
    home: int | None
    gap: int | None
    tried: bool
    declares_held: bool | None
    independently_held: bool | None

@dataclass(frozen=True)
class Weekly:
    scheduled: int
    home_n: int
    home_mean: Q | None
    home_abs_max: int | None
    gap_n: int
    gap_median: Q | None
    gap_abs_max: int | None
    attempts: int
    unknown_declaration: int
    declared_positive: int
    verified_held: int
    false_hold: int
    missing_witness: int
    false_among_judged: Q | None
    false_among_positive_bounds: tuple[Q,Q] | None

def groups(rows,references):
    collected,seen={},set()
    for r in rows:
        if (any(not isinstance(x,str) or not x.strip() for x in (r.week,r.config,r.key))
            or (r.week,r.config,r.key) in seen or r.config not in references
            or any(x is not None and type(x) is not int for x in (r.home,r.gap))
            or type(r.tried) is not bool
            or any(x is not None and type(x) is not bool for x in (r.declares_held,r.independently_held))
            or (not r.tried and (r.declares_held is not None or r.independently_held is not None))):
            raise ValueError('invalid classroom provenance or semantics')
        seen.add((r.week,r.config,r.key))
        collected.setdefault((r.week,r.config),[]).append(r)
    result={}
    for (w,c),rr in collected.items():
        reference=references[c]
        if (not isinstance(reference,tuple) or len(reference)!=2
            or any(type(x) is not int for x in reference)):
            raise ValueError('invalid reference')
        home=[r.home-reference[0] for r in rr if r.home is not None]
        gap=sorted(r.gap-reference[1] for r in rr if r.gap is not None)
        tried=[r for r in rr if r.tried]
        positives=[r for r in tried if r.declares_held is True]
        positive=len(positives)
        good=sum(r.independently_held is True for r in positives)
        false=sum(r.independently_held is False for r in positives)
        unknown=positive-good-false
        result[(w,c)]=Weekly(len(rr),len(home),Q(sum(home),len(home)) if home else None,
             max(map(abs,home)) if home else None,len(gap),
             Q(gap[len(gap)//2]+gap[(len(gap)-1)//2],2) if gap else None,
             max(map(abs,gap)) if gap else None,len(tried),
             sum(r.declares_held is None for r in tried),positive,good,false,unknown,
             Q(false,false+good) if false+good else None,
             (Q(false,positive),Q(false+unknown,positive)) if positive else None)
    return result
