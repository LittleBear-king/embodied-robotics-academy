from fractions import Fraction as F
from math import floor
from pathlib import Path
import json


def geom(m):
    w,h=m['width'],m['height']
    k=m['turn']
    s=F(m['r'])
    if type(w) is not int or type(h) is not int or min(w,h)<=0 or s<=0 or k not in range(4):
        raise ValueError('bad grid')
    return w,h,k,s,tuple(map(F,m['origin']))


def rot(x,y,k):
    for _ in range(k%4):
        x,y=-y,x
    return x,y


def grid(m,p):
    w,h,k,s,(x,y)=geom(m)
    u,v=rot(F(p[0])-x,F(p[1])-y,-k)
    i,j=floor(u/s),floor(v/s)
    return (i,j) if 0<=i<w and 0<=j<h else None


def linear(m,ij):
    w,h,*_=geom(m)
    i,j=ij
    if type(i) is not int or type(j) is not int or not (0<=i<w and 0<=j<h):
        raise ValueError('invalid cell')
    return j*w+i


def inverse(m,k):
    w,h,*_=geom(m)
    if type(k) is not int or not 0<=k<w*h:
        raise ValueError('invalid address')
    j,i=divmod(k,w)
    return i,j


def center(m,ij):
    linear(m,ij)
    _,_,k,r,(x,y)=geom(m)
    i,j=ij
    u,v=rot(r*(i+F(1,2)),r*(j+F(1,2)),k)
    return x+u,y+v


def display(m,ij):
    linear(m,ij)
    return (ij[0],m['height']-1-ij[1])


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps({'cells':[grid(c['map'],p) for p in c['points']],
                      'last_center':center(c['rotated'],(2,1)),
                      'display':display(c['map'],(2,1)),
                      'address':linear(c['map'],(2,1))},
                     default=str,sort_keys=True))
