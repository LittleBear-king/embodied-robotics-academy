"""Synthetic interval classification: not a switching pattern or device control."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Segment:
    lo:int
    hi:int
    paths:frozenset[str]
def review(segments, channel, window, guard):
    if channel not in {'high','low','inline'} or guard<0: raise ValueError("invalid policy")
    lo,hi=window
    if lo>=hi: raise ValueError("invalid window")
    end=None
    segments=tuple(segments)
    for seg in segments:
        if seg.lo>=seg.hi or (end is not None and seg.lo<end) or not seg.paths<= {'high','low','inline'}:
            raise ValueError("invalid segment")
        end=seg.hi
    if any(channel in s.paths and s.lo+guard<=lo and hi<=s.hi-guard for s in segments):
        return 'observable'
    return 'not-certified'
if __name__=='__main__':
    s=[Segment(0,5,frozenset({'low','inline'})),Segment(5,10,frozenset({'high','inline'}))]
    print([(c,review(s,c,(6,8),1)) for c in ('low','high','inline')])
