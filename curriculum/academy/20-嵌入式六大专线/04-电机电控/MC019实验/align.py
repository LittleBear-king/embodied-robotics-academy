"""Synthetic interval match and competing explanations; no external input."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Observation:
    lo:int
    hi:int
    epoch:str
    low_voltage:bool
def compare(curr_start,curr_end,epoch,observations,within_limit):
    if curr_start>=curr_end or not epoch:
        raise ValueError('invalid target')
    for o in observations:
        if o.lo>=o.hi or not o.epoch: raise ValueError('invalid observation')
    eligible=[o for o in observations if o.epoch==epoch and o.lo<=curr_start and curr_end<=o.hi]
    kinds={o.low_voltage for o in eligible}
    if not kinds: return 'unaligned'
    if len(kinds)>1: return 'conflict'
    low=next(iter(kinds))
    if low and not within_limit: return 'both-candidates'
    if low: return 'voltage-candidate'
    if not within_limit: return 'current-candidate'
    return 'neither-in-model'
if __name__=='__main__':
    events=[Observation(4,9,'run-A',True)]
    print(compare(5,8,'run-A',events,False))
