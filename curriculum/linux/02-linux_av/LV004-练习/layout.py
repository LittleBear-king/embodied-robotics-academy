"""合成声道布局实验。没有音频或系统设备访问。"""
import csv, sys

def layout(frames, roles, planar=False):
    if not roles or len(set(roles))!=len(roles): raise ValueError('roles')
    if any(len(frame)!=len(roles) for frame in frames): raise ValueError('frame')
    f=len(frames)
    return sorted((( (c*f+n if planar else n*len(roles)+c),n,role,frame[c])
                   for n,frame in enumerate(frames) for c,role in enumerate(roles)))

def deinterleave(samples,channel_count):
    if channel_count<=0 or len(samples)%channel_count: raise ValueError('partial frame')
    return [list(samples[c::channel_count]) for c in range(channel_count)]

class Join:
    def __init__(self,frame_bytes):
        if frame_bytes<=0: raise ValueError('frame_bytes')
        self.frame_bytes=frame_bytes
        self.tail=b''
        self.closed=False
    def feed(self,block):
        if self.closed: raise ValueError('closed')
        data=self.tail+block
        length=len(data)//self.frame_bytes*self.frame_bytes
        self.tail=data[length:]
        return data[:length]
    def close(self):
        self.closed=True
        if self.tail: raise ValueError('truncated')

def remap(ordered,source,target):
    if len(set(source))!=len(source) or len(set(target))!=len(target) or set(source)!=set(target):
        raise ValueError('role mismatch')
    if any(len(fr)!=len(source) for fr in ordered): raise ValueError('frame')
    return [tuple(fr[source.index(i)] for i in target) for fr in ordered]

def table():
    yield ('layout','sample_offset[count]','byte_offset[B]','frame[count]','time[us]','role','value[count]')
    for is_planar in (False,True):
        for offset,frame,role,value in layout([(11,-31),(13,-37),(17,-43)],('L','R'),is_planar):
            yield ('planar' if is_planar else 'interleaved',offset,offset*2,frame,frame*125,role,value)
if __name__=='__main__': csv.writer(sys.stdout,lineterminator='\n').writerows(table())
