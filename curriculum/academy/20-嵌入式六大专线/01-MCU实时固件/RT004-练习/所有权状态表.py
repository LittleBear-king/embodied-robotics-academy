"""两位虚构状态寄存器，事件置位饱和；无硬件访问。"""
from dataclasses import dataclass
A,B=1,2
MASK=A|B
@dataclass
class Register:
    bits:int=0
    trace:list|None=None
    def record(self,action,n):
        if self.trace is not None:self.trace.append((action,n,self.bits))
    def event(self,n):
        self.bits|=n&MASK
        self.record('event',n)
    def read(self,clear_on_read=False):
        value=self.bits
        if clear_on_read:self.bits=0
        self.record('read_clear' if clear_on_read else 'read',value)
        return value
    def acknowledge(self,n,coincident=0,set_wins=True):
        if set_wins:self.bits=(self.bits&~n)|(coincident&MASK)
        else:self.bits=(self.bits|(coincident&MASK))&~n
        self.record('w1c',n)

def exhaustive():
    for old in range(4):
        for acknowledge in range(4):
            for arrival in range(4):
                for set_wins in (False,True):
                    r=Register(old)
                    r.acknowledge(acknowledge,arrival,set_wins)
                    yield (old,acknowledge,arrival,set_wins,r.bits)

if __name__=='__main__':
    print('old clear simultaneous set_wins final')
    for row in exhaustive():print(*row)
