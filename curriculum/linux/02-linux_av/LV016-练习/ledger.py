"""合成读取聚合账本；无真实 I/O。"""
from dataclasses import dataclass
import csv,sys
@dataclass(frozen=True)
class Reply:
    kind:str
    count:int=0
    data:bytes=b''
class Ledger:
    def __init__(self,need,width):
        if need<=0 or width<=0:raise ValueError('contract')
        self.need,self.width=need,width
        self.payload=bytearray()
        self.state='collecting'
    @property
    def received(self): return len(self.payload)//self.width
    @property
    def remaining(self): return self.need-self.received
    def apply(self,asked,r):
        if self.state!='collecting' or not 0<asked<=self.remaining:
            raise ValueError('invalid request in this epoch')
        if r.kind=='data':
            if not 0<r.count<=asked or len(r.data)!=r.count*self.width:
                raise ValueError('invalid complete frames')
            self.payload.extend(r.data)
            if self.remaining==0:self.state='complete'
        elif r.kind in ('wait','fault','end'):
            if r.count or r.data:raise ValueError('status must have no payload')
            if r.kind=='fault':self.state='faulted'
            if r.kind=='end':self.state='ended-incomplete'
        else:raise ValueError('status')
def table():
    yield ('case','step','asked[frame]','actual[frame]','valid_before[B]',
           'valid_after[B]','remaining[frame]','status','state','retained_hex')
    a=bytes.fromhex('01 00 ff ff 02 00 fe ff')
    b=bytes.fromhex('03 00 fd ff')
    c=bytes.fromhex('04 00 fc ff 05 00 fb ff')
    for name,replies in [('full',[Reply('data',2,a),Reply('wait'),Reply('data',1,b),Reply('data',2,c)]),
                         ('faulted',[Reply('data',2,a),Reply('fault')]),
                         ('early_end',[Reply('data',1,b),Reply('end')])]:
        l=Ledger(5,4)
        for i,r in enumerate(replies):
            asked=l.remaining
            old=len(l.payload)
            l.apply(asked,r)
            yield name,i,asked,r.count,old,len(l.payload),l.remaining,r.kind,l.state,l.payload.hex(' ')
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
