"""虚构自由运行表盘；只做纯离线确定性交错。"""
from dataclasses import dataclass,field
from itertools import product

@dataclass
class Bus:
    value:int
    gaps:tuple
    width:int=2
    trace:list=field(default_factory=list)
    i:int=0
    latched:int|None=None
    def read(self, kind):
        assert self.i<len(self.gaps)
        radix = 1<<self.width
        self.value=(self.value+self.gaps[self.i])%(radix*radix)
        self.i+=1
        hi,lo=divmod(self.value,radix)
        if kind=='latch':
            self.latched=hi
            result=lo
        elif kind=='hold':
            if self.latched is None: raise ValueError('未锁存')
            result=self.latched
            self.latched=None
        else: result={'hi':hi,'lo':lo}[kind]
        self.trace.append((kind,self.value,result))
        return result

def read_pair(bus, order):
    if order=='HL':
        hi,lo=bus.read('hi'),bus.read('lo')
    elif order=='LH':
        lo,hi=bus.read('lo'),bus.read('hi')
    elif order=='latch':
        lo,hi=bus.read('latch'),bus.read('hold')
    else: raise ValueError(order)
    return (hi<<bus.width)|lo

def validated(bus, max_attempts):
    for i in range(max_attempts):
        hi=bus.read('hi')
        lo=bus.read('lo')
        check=bus.read('hi')
        if hi==check:
            return hi<<bus.width|lo
    return None

def exhaustive():
    valid=rejected=0
    for start,(a,b) in product(range(16),product(range(5),repeat=2)):
        if a+b>12: continue
        bus=Bus(start,(0,a,b))
        answer=validated(bus,1)
        if answer is None: rejected+=1
        else:
            valid+=1
            assert answer==bus.trace[1][1]
    return valid,rejected

if __name__=='__main__':
    for order in ('HL','LH','latch'):
        bus=Bus(3,(0,1))
        print(order,read_pair(bus,order),bus.trace)
    bus=Bus(3,(0,1,12))
    print('ABA',validated(bus,1),bus.trace)
    print('可靠域的通过与拒绝',exhaustive())
