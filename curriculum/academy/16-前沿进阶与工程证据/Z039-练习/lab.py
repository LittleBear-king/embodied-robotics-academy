import argparse
from itertools import product
import json
from pathlib import Path


LIMIT=4
MID=(None,(0,0),(0,2),(1,3),(2,2),(5,5))


def evaluate(total,moment,mid):
    if mid is not None and mid[0]>mid[1]:
        return {'kind':'invalid','loads':[],'positive':None}
    found=[]
    if moment%2==0:
        d=moment//2
        for c in range(LIMIT+1):
            if mid is not None and not mid[0]<=c<=mid[1]:
                continue
            z=total-c+d
            if z%2:
                continue
            l=z//2
            r=l-d
            if 0<=l<=LIMIT and 0<=r<=LIMIT:
                found.append([l,c,r])
    found.sort()
    status=None
    if found:
        status=[]
        for values in zip(*found):
            status.append('yes' if min(values)>0 else 'no' if max(values)==0 else 'mixed')
    return {'kind':'none' if not found else 'one' if len(found)==1 else 'many',
            'loads':found,'positive':status}


def compat(force,gap=None):
    return [g for g in (0,1) if force*g==0 and (gap is None or g==gap)]


def dynamics(s0,s1,gain):
    if s1 is None:
        return list(range(-2,3))
    if not gain:
        return list(range(-2,3)) if s0==s1 else []
    raw=s1-s0
    d,rem=divmod(raw,gain)
    return [d] if rem==0 and -2<=d<=2 else []


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    cases=[(4,0,a) for a in MID]+[(4,0,(3,1)),(6,4,None),(0,0,None),(2,-4,None)]
    d=dict(model='paper-contact-observability-v1',load_cases=[evaluate(*args) for args in cases],
           geometry=[compat(0),compat(0,1),compat(1),compat(1,1)],
           tangent=[[g,u] for g in compat(1) for u in (0,1)],
           dynamics=[dynamics(1,None,1),dynamics(1,1,0),dynamics(1,2,1),
                     dynamics(1,2,0),dynamics(1,2,2)],
           grid=[evaluate(f,m,c) for f,m,c in product(range(13),range(-9,10),MID)],
           time_grid=[dynamics(a,b,g) for a,b,g in product(range(-2,3),range(-6,7),range(3))])
    out.mkdir()
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
