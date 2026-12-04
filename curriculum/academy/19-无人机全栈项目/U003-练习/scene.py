"""Millimetre grid of an imaginary indoor room. No devices or network."""
from pathlib import Path
from html import escape
ROOM=(3400,2200,1800)
CELL=200
SCALE=10 # mm / SVG viewBox unit
MARGIN=40
ITEMS=(('table',400,400,800,400),('shelf',2000,1000,600,400))
POINTS=(('A',100,100,300),('B',3300,2100,1300),('C',1000,900,900))
def point(x,y,z):
    if any(type(v) is not int or not 0<=v<lim for v,lim in zip((x,y,z),ROOM)):
        raise ValueError("point outside half-open map or not integer mm")
    return x//CELL,y//CELL,z//CELL
def pixel(x,y): # closed drawing extent, unlike sample membership
    if not (0<=x<=ROOM[0] and 0<=y<=ROOM[1]): raise ValueError("drawing extent")
    return MARGIN+x/SCALE,MARGIN+(ROOM[1]-y)/SCALE
def inverse(u,v):
    return (u-MARGIN)*SCALE, ROOM[1]-(v-MARGIN)*SCALE
def covered(rect):
    _,x,y,w,h=rect
    if any(type(v) is not int for v in (x,y,w,h)) or min(w,h)<=0 or min(x,y)<0 or x+w>ROOM[0] or y+h>ROOM[1]:
        raise ValueError("bad rectangle")
    return {(i,j) for i in range(x//CELL,(x+w-1)//CELL+1)
                  for j in range(y//CELL,(y+h-1)//CELL+1)}
def render():
    w,h,_=ROOM
    elems=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 530 345">',
           '<title>Imaginary room, floor plan. Millimetres.</title>',
           '<rect width="530" height="345" fill="white"/>']
    def line(x,y,u,v,style):
        elems.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" {style}/>')
    def label(x,y,t):
        elems.append(f'<text x="{x}" y="{y}" font-size="10" fill="#172438">{escape(str(t))}</text>')
    for x in range(0,w+1,CELL): line(*pixel(x,0),*pixel(x,h),'stroke="#c6cbd2"')
    for y in range(0,h+1,CELL): line(*pixel(0,y),*pixel(w,y),'stroke="#c6cbd2"')
    for name,x,y,dx,dy in ITEMS:
        covered((name,x,y,dx,dy))
        u,v=pixel(x,y+dy)
        elems.append(f'<rect x="{u}" y="{v}" width="{dx/SCALE}" height="{dy/SCALE}" fill="#93bcb0" />')
        label(u+2,v+12,name)
    for name,x,y,z in POINTS:
        point(x,y,z);u,v=pixel(x,y)
        elems.append(f'<circle cx="{u}" cy="{v}" r="3" fill="#743653"/>')
        label(u+4,v+3,f'{name} z={z}')
    label(40,283,'O (0,0)     +X right     +Y up     +Z out of floor')
    label(40,301,'Room X 3400 mm; Y 2200 mm; Z 1800 mm; grid 200 mm.')
    line(40,316,140,316,'stroke="black" stroke-width="3"')
    label(146,320,'1000 mm     plan view only; synthetic example')
    elems.append('</svg>')
    return '\n'.join(elems)
if __name__=='__main__':
    out=Path(__file__).with_name('scene.svg')
    out.write_text(render(),encoding='utf-8')
    print('room cells:', tuple(v//CELL for v in ROOM))
    print('samples:',[point(*p[1:]) for p in POINTS])
    print('footprint cells:',[len(covered(r)) for r in ITEMS])
