"""训练用自动/显式起动和可用量通知，不是 ALSA 实现。"""
import csv,sys

class Playback:
    def __init__(self,capacity,threshold,avail_min):
        if not 0<avail_min<=capacity or threshold<=0:raise ValueError('contract')
        self.capacity,self.threshold,self.avail_min=capacity,threshold,avail_min
        self.used,self.state=0,'prepared'
    @property
    def writable(self):return self.capacity-self.used
    @property
    def ready_hint(self):return self.state!='xrun' and self.writable>=self.avail_min
    def write(self,n):
        if self.state=='xrun' or n<0:raise ValueError('write')
        accepted=min(n,self.writable)
        self.used+=accepted
        if self.state=='prepared' and self.used>=self.threshold:self.state='running'
        return accepted
    def start(self):
        if self.state!='prepared':raise ValueError('start')
        self.state='running'
    def advance(self,n):
        if n<0:raise ValueError('advance')
        if self.state=='prepared':return 0,'not-running'
        if self.state=='xrun':raise ValueError('advance in xrun')
        consumed=min(n,self.used)
        self.used-=consumed
        if consumed<n:
            self.state='xrun'
            return consumed,'underrun'
        return consumed,'none'

def table():
    yield ('mode','step','event','request[frames]','acted[frames]','capacity[frames]',
           'start_threshold[frames]','avail_min[frames]','used[frames]','writable[frames]',
           'state','ready_hint','error_or_note')
    for label,t in [('auto',6),('manual',9)]:
        p=Playback(8,t,4)
        actions=[('write',4),('advance',1),('write',2)]
        if label=='manual':actions.append(('start',0))
        actions += [('advance',3),('advance',5)]
        for i,(op,n) in enumerate(actions):
            note='none'
            if op=='write':got=p.write(n)
            elif op=='advance':got,note=p.advance(n)
            else:p.start();got=0
            yield (label,i,op,n,got,p.capacity,p.threshold,p.avail_min,p.used,p.writable,
                   p.state,int(p.ready_hint),note)
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
