"""双方向合成推进与历史分代。不是 ALSA 恢复器。"""
import csv,sys
class Model:
    def __init__(self,dir,capacity,initial):
        if dir not in ('play','capture') or not 0<=initial<=capacity or capacity<1:
            raise ValueError('contract')
        self.dir,self.capacity,self.used=dir,capacity,initial
        self.epoch=0
        self.state='running'
        self.offered,self.processed,self.short=0,0,0
    def operator(self,n):
        if self.state!='running' or n<0:raise ValueError('operator')
        accepted=min(n,self.capacity-self.used if self.dir=='play' else self.used)
        self.used+=accepted if self.dir=='play' else -accepted
        return accepted
    def hw(self,n):
        if self.state!='running' or n<0:raise ValueError('hardware')
        done=min(n,self.used if self.dir=='play' else self.capacity-self.used)
        self.used+=-done if self.dir=='play' else done
        self.offered+=n
        self.processed+=done
        self.short+=n-done
        if done<n:
            self.state='underrun' if self.dir=='play' else 'overrun'
        return done
    def new_epoch(self,base):
        if self.state=='running' or not 0<=base<=self.capacity:
            raise ValueError('new segment requires fault and valid initial occupancy')
        self.epoch+=1
        self.used=base
        self.state='running'

def table():
    yield ('dir','event','epoch','N[frame]','acted[frame]',
           'used[frame]','free[frame]','hw_requested_total[frame]',
           'hw_done_total[frame]','hw_short_total[frame]','status')
    for d,b in [('play',4),('capture',2)]:
        q=Model(d,6,b)
        for event,n in [('operator',1),('hw',3),('hw',5),('restart',b),('hw',1)]:
            if event=='operator': acted=q.operator(n)
            elif event=='hw': acted=q.hw(n)
            else:q.new_epoch(n);acted=0
            yield d,event,q.epoch,n,acted,q.used,q.capacity-q.used,q.offered,q.processed,q.short,q.state
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
