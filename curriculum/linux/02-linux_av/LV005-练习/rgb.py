"""只处理合成内存图像；不采集、不显示、不调用设备。"""
import csv,sys

PIXELS=[[(231,17,9),(11,202,28),(46,61,179)],
        [(7,31,137),(144,58,39),(101,113,121)]]
ORDERS=('RGB','BGR','RGBA','BGRA')
def build(rows,order,stride):
    if order not in ORDERS or not rows or not rows[0]: raise ValueError('shape')
    width=len(rows[0])
    if stride<width*len(order) or any(len(row)!=width for row in rows):
        raise ValueError('stride')
    out=bytearray()
    for row in rows:
        for r,g,b in row:
            v={'R':r,'G':g,'B':b,'A':255}
            out.extend(v[k] for k in order)
        out.extend([0xcd]*(stride-width*len(order)))
    return bytes(out)

def read(raw,width,height,order,stride):
    if order not in ORDERS or width<=0 or height<=0 or stride<width*len(order):
        raise ValueError('shape')
    if len(raw)!=height*stride: raise ValueError('complete synthetic image expected')
    index=[order.index(k) for k in 'RGB']
    return [[tuple(raw[y*stride+x*len(order)+i] for i in index)
             for x in range(width)] for y in range(height)]

def roi_offset(x,y,width,height,bpp,stride):
    if not 0<=x<width or not 0<=y<height or bpp<=0 or stride<width*bpp:
        raise ValueError('outside valid image')
    return y*stride+x*bpp

def table():
    yield ('layout','x[px]','y[px]','stride[B]','byte_offset[B]','raw_hex','R[count]','G[count]','B[count]')
    for order in ORDERS:
        stride=16
        raw=build(PIXELS,order,stride)
        rows=read(raw,3,2,order,stride)
        for y,row in enumerate(rows):
            for x,pixel in enumerate(row):
                start=roi_offset(x,y,3,2,len(order),stride)
                yield (order,x,y,stride,start,raw[start:start+len(order)].hex(' '),*pixel)
if __name__=='__main__':
    csv.writer(sys.stdout,lineterminator='\n').writerows(table())
