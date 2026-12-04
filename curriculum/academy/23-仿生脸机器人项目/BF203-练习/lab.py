"""Independent synthetic camera observations in mm. No hardware or third party packages."""
import csv, math, sys
from pathlib import Path
from xml.sax.saxutils import escape
OUT=Path(__file__).with_name('output')
BASE=50.0
def measure(gap,width,depth,yaw,visible):
    if not visible or abs(yaw)>10 or width<=0 or gap<0:
        return None,None,None
    a=gap/BASE
    w=1-width/BASE
    if depth is None:
        return a,w,None
    r=(w+depth/10)/2
    return a,w,r
def run():
    # label, gap, width, measured forward excursion, yaw deg, visibility, audio RMS
    rows=[
        ('乌',6,34,6,0,True,.12),('啊',24,48,1,0,True,.12),('衣',6,55,0,0,True,.12),
        ('窄而平',6,34,0,0,True,.12),('侧视缺测',6,34,None,0,True,.12),
        ('偏航超界',6,34,6,25,True,.12),('遮挡',24,48,1,0,False,.12)]
    m=[measure(*r[1:6]) for r in rows]
    assert math.isclose(m[0][0],m[2][0]) and m[0][2]>m[2][2]
    assert m[3][1]==m[0][1] and m[3][2]!=m[0][2]
    assert m[4][0] is not None and m[4][2] is None
    assert m[5]==m[6]==(None,None,None)
    assert len({r[-1] for r in rows})==1 and len({m[i] for i in range(3)})==3
    OUT.mkdir(exist_ok=True)
    with (OUT/'measurements.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow('label gap_mm width_mm depth_mm yaw_deg visible rms aperture narrowing round_proxy'.split())
        w.writerows([*r,*p] for r,p in zip(rows,m))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="420" viewBox="0 0 640 420"><rect width="640" height="420" fill="white"/><path d="M60 20V350H610" fill="none" stroke="black"/><text x="270" y="396">A：开口量，向右增大</text><text x="65" y="20">R：圆唇代理量，向上增大</text>']
    for r,(a,_,p) in zip(rows,m):
        if p is not None:
            x,y=60+900*a,310-500*p
            svg += [f'<circle cx="{x}" cy="{y}" r="5" fill="teal"/><text x="{x+8}" y="{y}">{escape(r[0])} ({a:.2f}, {p:.2f})</text>']
    (OUT/'map.svg').write_text(''.join(svg)+'</svg>\n')
    print('7 synthetic observations; 6 assertions passed.')
if __name__=='__main__': run()
