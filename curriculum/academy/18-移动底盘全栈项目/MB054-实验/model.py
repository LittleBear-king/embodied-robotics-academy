from fractions import Fraction as F
from pathlib import Path
import json


def normalize(bounds):
    if bounds is None or len(bounds)!=2 or any(x is None for x in bounds):
        return None
    a,b=map(F,bounds)
    return (a,b) if a<=b else None


def overlaps(a,b):
    return max(a[0],b[0])<=min(a[1],b[1])


def assess(c):
    if (c.get('kind')!='measured_wheels' or c.get('external_valid') is not True
        or c.get('external_independent') is not True or c.get('reference')!='axle_forward'
        or not c.get('era') or c['era']!=c.get('external_era')
        or c.get('window') is None or c['window']!=c.get('external_window')
        or len(c['window'])!=2 or None in c['window'] or c['window'][0]>=c['window'][1]):
        return {'status':'uncomparable'}
    l,r,e=[normalize(c.get(k)) for k in ('left','right','external')]
    if None in (l,r,e) or c['track']<=0 or c['threshold']<0:
        return {'status':'uncomparable'}
    p=((l[0]+r[0])/2,(l[1]+r[1])/2)
    yaw=((r[0]-l[1])/c['track'],(r[1]-l[0])/c['track'])
    d=(p[0]-e[1],p[1]-e[0])
    t=F(c['threshold'])
    if not overlaps(d,(-t,t)):
        status='incompatible'
    elif -t<=d[0] and d[1]<=t:
        status='compatible'
    else:
        status='ambiguous'
    report={'status':status,'prediction':p,'yaw_prediction':yaw,'residual':d}
    if status=='incompatible':
        hypotheses={'wheel_relation_mismatch':e,'external_observation_failure':p}
        w=normalize(c.get('witness')) if c.get('witness_contract') is True else None
        report['witness_used']=w is not None
        report['remaining']=[key for key,b in hypotheses.items() if w is None or overlaps(w,b)]
    return report


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    data=load()
    print(json.dumps({key:assess(dict(data['base'],**patch)) for key,patch in data['variants'].items()},default=str,sort_keys=True))
