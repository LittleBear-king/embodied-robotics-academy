"""按帧推进虚构播放，不调用声卡、线程或真实时钟。"""
from fractions import Fraction as F
import csv,sys

def trace(capacity,period,chunk,delays):
    if not 0<period<=capacity or chunk<=0 or any(d<0 for d in delays):
        raise ValueError('invalid simulated contract')
    clock=0
    queued=capacity
    for i,delay in enumerate(delays):
        requested=period+delay
        consumed=min(queued,requested)
        queued-=consumed
        clock+=requested
        event='ok' if consumed==requested else 'underrun'
        filled=min(chunk,capacity-queued) if event=='ok' else 0
        queued+=filled
        yield i,delay,requested,consumed,filled,queued,clock,event
        if event!='ok':break

def table():
    yield ('case','capacity[frame]','period[frame]','batch[frame]','event_index',
           'extra_wait[frame]','played_request[frame]','consumed[frame]',
           'refill[frame]','queued_after[frame]','clock[frame]','time[ms]','state')
    for label,c,p,b,sequences in [
        ('steady',12,4,4,[0,0,0,0]),('late_small',8,4,4,[0,5,0]),
        ('late_large',12,4,4,[0,5,0]),('slow_supply',12,4,3,[0]*12)]:
        for row in trace(c,p,b,sequences):
            yield (label,c,p,b,*row[:-1],F(row[-2],48),row[-1])
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
