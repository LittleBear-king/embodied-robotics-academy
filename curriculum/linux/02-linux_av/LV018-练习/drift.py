"""确定性计数校验，无时钟或设备访问。逐段不得跨 xrun。"""
import csv,sys
from dataclasses import dataclass
from fractions import Fraction as F
@dataclass(frozen=True)
class Snap:
    segment:int
    seconds:int
    capture:int
    playback:int
    queued:int
    event:str='ok'

def estimate(a,b):
    if (a.segment!=b.segment or a.event!='ok' or b.event!='ok' or b.seconds<=a.seconds
       or b.capture<a.capture or b.playback<=a.playback or min(a.queued,b.queued)<0):
        raise ValueError('noncomparable snapshots')
    ca,pl=b.capture-a.capture,b.playback-a.playback
    if b.queued-a.queued!=ca-pl:raise ValueError('mass balance')
    return F(ca,b.seconds-a.seconds),F(pl,b.seconds-a.seconds),F((ca-pl)*1_000_000,pl)

def table():
    yield ('scenario','segment','reference[s]','capture[frames]','playback[frames]',
           'queued[frames]','event','relative_rate[ppm]')
    for name,drift in [('nominal',0),('plus100',24),('minus100',-24)]:
        a=Snap(0,0,0,0,1000)
        yield name,a.segment,0,0,0,1000,'ok',''
        for i in range(1,5):
            b=Snap(0,5*i,240000*i+drift*i,240000*i,1000+drift*i)
            yield name,b.segment,b.seconds,b.capture,b.playback,b.queued,b.event,estimate(a,b)[2]
    for s in [Snap(0,0,0,0,5),Snap(0,5,240024,240000,0,'xrun'),Snap(1,10,0,0,5)]:
        yield 'gap',s.segment,s.seconds,s.capture,s.playback,s.queued,s.event,''
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
