"""虚构 8 位平面，简单盒均值+复制复原；非视频标准编码器。"""
import csv,sys

MODES={'444':(1,1),'422':(2,1),'420':(2,2)}
Y=[[40,72,104,136],[48,80,112,144],[56,88,120,152],[64,96,128,160]]
CB=[[20,220,20,220],[40,200,40,200],[80,160,80,160],[60,180,60,180]]
CR=[[30,30,220,220],[210,210,40,40],[80,80,140,140],[160,160,120,120]]

def dims(rows):
    if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows):
        raise ValueError('shape')
    return len(rows[0]),len(rows)

def shrink(rows,mode):
    w,h=dims(rows)
    sx,sy=MODES[mode]
    if w%sx or h%sy:raise ValueError('exercise requires complete blocks')
    if any(not isinstance(v,int) or not 0<=v<=255 for r in rows for v in r):
        raise ValueError('8-bit code')
    n=sx*sy
    return [[(sum(v for r in rows[y:y+sy] for v in r[x:x+sx])+n//2)//n
             for x in range(0,w,sx)] for y in range(0,h,sy)]

def restore(rows,mode):
    dims(rows)
    sx,sy=MODES[mode]
    return [[v for v in r for _ in range(sx)] for r in rows for _ in range(sy)]

def measured_luma(y,cb,cr,mode):
    if dims(y)!=dims(cb) or dims(y)!=dims(cr):raise ValueError('plane mismatch')
    return [row[:] for row in y],shrink(cb,mode),shrink(cr,mode)

def table():
    yield ('mode','plane','x[grid]','y[grid]','anchor_x[luma_px]',
           'anchor_y[luma_px]','coverage_w[luma_px]','coverage_h[luma_px]','code[count]')
    for mode,(sx,sy) in MODES.items():
        for name,plane,xstep,ystep in zip(('Y','Cb','Cr'),measured_luma(Y,CB,CR,mode),(1,sx,sx),(1,sy,sy)):
            for y,row in enumerate(plane):
                for x,v in enumerate(row):
                    yield (mode,name,x,y,x*xstep,y*ystep,xstep,ystep,v)
if __name__=='__main__': csv.writer(sys.stdout,lineterminator='\n').writerows(table())
