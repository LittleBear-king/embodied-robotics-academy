"""合成元组能力集合；不是 ALSA 的具体约束求解器。"""
import csv,sys
from dataclasses import dataclass
from fractions import Fraction as F
@dataclass(frozen=True)
class Mode:
    rate:int
    channels:int
    fmt:str
    period:int
    capacity:int

MODES=(Mode(48000,2,'S16_LE',240,960),Mode(48000,2,'S16_LE',480,1920),
       Mode(44100,2,'S16_LE',441,1764),Mode(48000,1,'S16_LE',120,480),
       Mode(48000,2,'S32_LE',480,1920))
def choose(request, caps=MODES, *, allow_rate=False,allow_period=False):
    keep=[m for m in caps if (m.channels,m.fmt)==(request.channels,request.fmt)
          and (allow_rate or m.rate==request.rate)
          and (allow_period or (m.period,m.capacity)==(request.period,request.capacity))]
    if not keep:return None,'no-compatible-tuple'
    best=min(keep,key=lambda m:(abs(m.rate-request.rate),abs(m.period-request.period),
                                abs(m.capacity-request.capacity),m.rate,m.period,m.capacity))
    return best,'exact' if best==request else 'adjusted'
def metrics(mode):
    width={'S16_LE':2,'S32_LE':4}[mode.fmt]
    return mode.channels*width,F(mode.period*1000,mode.rate),F(mode.capacity*1000,mode.rate)
def table():
    yield ('case','requested_rate[frame/s]','requested_period[frame]',
           'requested_capacity[frame]','state_or_error','effective_rate[frame/s]',
           'period[frame]','capacity[frame]','frame_width[B]','period[ms]','capacity[ms]')
    for name,m,ar,ap in [('exact',MODES[0],False,False),
                         ('impossible',Mode(44100,2,'S16_LE',240,960),False,False),
                         ('allow_period',Mode(44100,2,'S16_LE',240,960),False,True),
                         ('allow_rate',Mode(47999,2,'S16_LE',240,960),True,False),
                         ('no_channel_fallback',Mode(48000,3,'S16_LE',240,960),True,True)]:
        e,s=choose(m,allow_rate=ar,allow_period=ap)
        yield (name,m.rate,m.period,m.capacity,s,
               *((e.rate,e.period,e.capacity,*metrics(e)) if e else ('',)*6))
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
