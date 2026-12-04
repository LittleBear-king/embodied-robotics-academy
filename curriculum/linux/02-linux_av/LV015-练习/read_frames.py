"""内存交错接口，仅模拟应用帧计数与调用响应。"""
from collections import deque
from dataclasses import dataclass
import csv,sys

@dataclass(frozen=True)
class Reply:
    status:str
    returned:int
    payload:bytes

class Capture:
    def __init__(self,channels,capacity):
        if channels<=0 or capacity<=0:raise ValueError('contract')
        self.channels,self.capacity=channels,capacity
        self.q=deque()
        self.xrun=False
    def supply(self,frames):
        if self.xrun:raise ValueError('xrun')
        data=[tuple(frame) for frame in frames]
        if any(len(frame)!=self.channels or any(not -32768<=x<=32767 for x in frame) for frame in data):
            raise ValueError('invalid s16 frame')
        accepted=min(len(data),self.capacity-len(self.q))
        self.q.extend(data[:accepted])
        self.xrun=accepted<len(data)
        return accepted
    def read(self,requested):
        if requested<=0:raise ValueError('request frames')
        if self.xrun:return Reply('xrun',0,b'')
        count=min(requested,len(self.q))
        frames=[self.q.popleft() for _ in range(count)]
        data=b''.join(v.to_bytes(2,'little',signed=True) for f in frames for v in f)
        return Reply('ok' if count==requested else 'short' if count else 'again',count,data)

def decode(reply,channels):
    if channels<=0 or len(reply.payload)!=reply.returned*channels*2:raise ValueError('payload count')
    nums=[int.from_bytes(reply.payload[i:i+2],'little',signed=True)
          for i in range(0,len(reply.payload),2)]
    return [tuple(nums[i:i+channels]) for i in range(0,len(nums),channels)]

def table():
    yield ('step','event','request[frame]','acted[frame]','retained[frame]',
           'payload[B]','status','raw_hex','decoded_frame_tuples')
    c=Capture(2,3)
    for i,(op,arg) in enumerate([('supply',[(11,-31),(13,-37)]),('read',1),('read',2),
                                 ('read',1),('supply',[(1,-1)]*4),('read',1)]):
        if op=='supply':
            acted=c.supply(arg);n=len(arg)
            r=Reply('overflow' if c.xrun else 'ok',0,b''); decoded=''
        else:
            n=arg;r=c.read(n);acted=r.returned;decoded=decode(r,2)
        yield (i,op,n,acted,len(c.q),len(r.payload),r.status,r.payload.hex(' '),decoded)
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
