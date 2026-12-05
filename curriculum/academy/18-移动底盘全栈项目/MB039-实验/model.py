from fractions import Fraction as F
from pathlib import Path
import json

def rotate(x,y,k):
    if type(k) is not int: raise ValueError('integral quarter turn')
    return ((x,y),(-y,x),(-x,-y),(y,-x))[k%4]

def combine(errors):
    x=y=F(0)
    k=0
    for dx,dy,dk in errors:
        if type(dk) is not int: raise ValueError('integral quarter turn')
        a,b=rotate(F(dx),F(dy),k)
        x,y,k=x+a,y+b,k+dk
        yield x,y,k

if __name__=='__main__':
    cards=json.loads(Path(__file__).with_name('cases.json').read_text())
    for key,cases in cards.items():
        data=list(combine(cases))
        print(key,';'.join(','.join(map(str,r)) for r in data),
              'peak_sq',max((x*x+y*y for x,y,k in data),default=F(0)))
