from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q

REASONS = ('stale','occluded','ambiguous','low_quality')

@dataclass(frozen=True)
class Card:
    placement: str
    reference: int | None
    prediction: int | None
    diagnostics: tuple[str,...] = ()

@dataclass(frozen=True)
class Report:
    total: int
    output: int
    reference: int
    paired: int
    pass_: int
    reasons: tuple[tuple[str,int],...]
    signed: Q | None
    absolute: Q | None
    maximum: int | None
    success_band: tuple[Q,Q] | None

def review(rows, tolerance=2):
    if type(tolerance) is not int or tolerance < 0:
        raise ValueError('invalid paper tolerance')
    seen = set()
    reasons = Counter()
    ref = out = 0
    errors = []
    for row in rows:
        if (not isinstance(row.placement,str) or not row.placement.strip()
                or row.placement in seen or any(x is not None and type(x) is not int
                           for x in (row.reference,row.prediction))
                or any(r not in REASONS for r in row.diagnostics)):
            raise ValueError('invalid or duplicate classroom placement')
        seen.add(row.placement)
        ref += row.reference is not None
        reason = next((r for r in REASONS if r in row.diagnostics),None)
        if reason is None and row.prediction is None:
            reason = 'no_response'
        if reason is not None:
            reasons[reason] += 1
            continue
        out += 1
        if row.reference is not None:
            errors.append(row.prediction - row.reference)
    total, pair = len(seen), len(errors)
    passed = sum(abs(e) <= tolerance for e in errors)
    return Report(total,out,ref,pair,passed,tuple(sorted(reasons.items())),
                  Q(sum(errors),pair) if pair else None,
                  Q(sum(map(abs,errors)),pair) if pair else None,
                  max(map(abs,errors)) if pair else None,
                  (Q(passed,total),Q(passed+out-pair,total)) if total else None)
