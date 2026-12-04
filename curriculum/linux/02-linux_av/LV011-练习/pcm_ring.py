"""确定性队列账本；不打开声卡也不等待真实时间。"""
import csv,sys

class Ring:
    def __init__(self, direction, capacity, period):
        if direction not in ('playback','capture') or not 0<period<=capacity:
            raise ValueError('invalid contract')
        self.direction,self.capacity,self.period=direction,capacity,period
        self.state,self.used,self.epoch='prepared',0,0
    def app(self,n):
        if self.state=='xrun' or n<0:raise ValueError('invalid application transfer')
        room=self.capacity-self.used if self.direction=='playback' else self.used
        done=min(n,room)
        self.used+=done if self.direction=='playback' else -done
        return done
    def start(self):
        if self.state!='prepared':raise ValueError('not prepared')
        self.state='running'
    def hardware(self,n):
        if self.state!='running' or n<0:raise ValueError('invalid hardware transfer')
        room=self.used if self.direction=='playback' else self.capacity-self.used
        done=min(n,room)
        self.used+=-done if self.direction=='playback' else done
        if done<n:
            self.state='xrun'
            return done,'underrun' if self.direction=='playback' else 'overrun'
        return done,'ok'
    def recover(self):
        if self.state!='xrun':raise ValueError('not xrun')
        self.epoch+=1
        self.state,self.used='prepared',0
    def table_row(self,label,request,done,event):
        return (self.direction,label,self.capacity,self.period,request,done,self.used,
                self.capacity-self.used,self.state,self.epoch,event)

def table():
    yield ('direction','event','capacity[frames]','period[frames]','request[frames]',
           'processed[frames]','used[frames]','space[frames]','state','epoch','error')
    for direction in ('playback','capture'):
        q=Ring(direction,8,2)
        yield q.table_row('create',0,0,'none')
        if direction=='playback':yield q.table_row('fill',6,q.app(6),'none')
        q.start()
        yield q.table_row('start',0,0,'none')
        done,err=q.hardware(4)
        yield q.table_row('hardware',4,done,err)
        done,err=q.hardware(6)
        yield q.table_row('hardware',6,done,err)
        q.recover()
        yield q.table_row('recover',0,0,'none')
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
