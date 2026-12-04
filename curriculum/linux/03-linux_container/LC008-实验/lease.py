"""玩具资源登记簿：合作式关闭，不充当真实权限或线程同步机制。"""
from dataclasses import dataclass
from enum import Enum,auto
class State(Enum):
    ACTIVE=auto()
    DRAINING=auto()
    RETIRED=auto()
@dataclass(frozen=True)
class Ref:
    slot: str
    generation: int
    token: int
class Registry:
    def __init__(self):
        self.slots={}
        self.counter=0
    def open(self,slot,content):
        if slot in self.slots:
            gen,old,loans,state=self.slots[slot]
            if state!=State.RETIRED: raise RuntimeError('occupied')
        else:
            gen=0
        self.slots[slot]=(gen+1,content,set(),State.ACTIVE)
    def borrow(self,slot):
        gen,content,loans,state=self.slots[slot]
        if state!=State.ACTIVE: raise RuntimeError('not accepting requests')
        self.counter+=1
        loans.add(self.counter)
        return Ref(slot,gen,self.counter)
    def verify(self,ref):
        gen,content,loans,state=self.slots[ref.slot]
        if ref.generation!=gen or ref.token not in loans: raise RuntimeError('stale reference')
        return gen,content,loans,state
    def read(self,ref):
        return self.verify(ref)[1]
    def release(self,ref):
        gen,content,loans,state=self.verify(ref)
        loans.remove(ref.token)
        if state==State.DRAINING and not loans:
            self.slots[ref.slot]=(gen,None,set(),State.RETIRED)
    def drain(self,slot):
        gen,content,loans,state=self.slots[slot]
        if state!=State.ACTIVE: raise RuntimeError('already closing')
        self.slots[slot]=(gen,content,loans,State.DRAINING) if loans else (gen,None,set(),State.RETIRED)
    def observe(self,slot):
        gen,_,loans,state=self.slots[slot]
        return gen,state,len(loans)
