"""合成半分面字节视图。独立分配的尺寸和偏移是题设。"""
import csv,sys
from dataclasses import dataclass
@dataclass(frozen=True)
class Plane:
    raw:bytes
    base:int
    rows:int
    cells:int
    step:int
    stride:int
    def address(self,x,y):
        if (self.rows<1 or self.cells<1 or self.step<1 or self.base<0 or
            self.stride<self.cells*self.step):
            raise ValueError('invalid layout')
        end=self.base+(self.rows-1)*self.stride+self.cells*self.step
        if end>len(self.raw): raise ValueError('truncated')
        if not 0<=x<self.cells or not 0<=y<self.rows: raise IndexError('outside plane')
        return self.base+y*self.stride+x*self.step
    def read(self,x,y):
        start=self.address(x,y)
        return self.raw[start:start+self.step]

def check(y,uv):
    if y.cells%2 or y.rows%2 or y.step!=1 or uv.step!=2 or (uv.cells*2,uv.rows*2)!=(y.cells,y.rows):
        raise ValueError('invalid 4:2:0 view')

def crop(y,uv,x0,y0,w,h):
    check(y,uv)
    if (x0<0 or y0<0 or w<=0 or h<=0 or any(v%2 for v in (x0,y0,w,h)) or
        x0+w>y.cells or y0+h>y.rows):
        raise ValueError('exercise requires contained even ROI')
    return (Plane(y.raw,y.address(x0,y0),h,w,1,y.stride),
            Plane(uv.raw,uv.address(x0//2,y0//2),h//2,w//2,2,uv.stride))

def fixture():
    y=bytes.fromhex('aa 10 11 12 13 cd cd 20 21 22 23 cd cd 30 31 32 33 cd cd 40 41 42 43')
    uv=bytes.fromhex('bb bb 60 a0 61 a1 ec ec ec 70 b0 71 b1')
    return Plane(y,1,4,4,1,6),Plane(uv,2,2,2,2,7)

def table():
    yield ('view','plane','x[grid]','y[grid]','base[B]','stride[B]','cell_step[B]','offset[B]','raw_hex')
    y,uv=fixture()
    for name,planes in [('whole',(y,uv)),('bottom_right',crop(y,uv,2,2,2,2))]:
        for channel,p in zip(('Y','CbCr'),planes):
            for yy in range(p.rows):
                for x in range(p.cells):
                    yield (name,channel,x,yy,p.base,p.stride,p.step,p.address(x,yy),p.read(x,yy).hex(' '))
if __name__=='__main__': csv.writer(sys.stdout,lineterminator='\n').writerows(table())
