from fractions import Fraction as F
from pathlib import Path
import json


def repeated(mean,z,prior,noise,k):
    p,r=F(prior),F(noise)
    if p<=0 or r<=0 or k<0:
        raise ValueError('out of scope')
    precision=1/p+k/r
    claimed=1/precision
    beta=claimed*k/r
    return {'mean':(1-beta)*mean+beta*z,'reported':claimed,
            'actual_duplicate':(1-beta)**2*p+beta**2*r}


def partial(common,first,second,polarity,weight):
    if polarity not in (-1,1):
        raise ValueError('bad polarity')
    c=common**2
    a=c+first**2
    b=c+second**2
    cross=polarity*c
    w=F(weight)
    independent=w*w*a+(1-w)**2*b
    return {'marginals':(a,b),'cross':cross,'reported_if_independent':independent,
            'actual':independent+2*w*(1-w)*cross}


def source_check(a,b):
    x,y=a.get('roots'),b.get('roots')
    if not x or not y:
        return 'unknown'
    x,y=set(x),set(y)
    if x==y and a.get('model')==b.get('model') and a.get('value')==b.get('value'):
        return 'duplicate_in_classroom'
    if x & y:
        return 'shared_need_joint_model'
    return 'disjoint_recorded_unknown_correlation'


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    d,e=c['repeat'],c['partial']
    print(json.dumps({
        'repeat':{str(k):repeated(d['mean'],d['z'],d['prior'],d['R'],k) for k in d['copies']},
        'partial':{str(s):partial(e['common'],e['first'],e['second'],s,e['weight']) for s in e['polarity']}},
        default=str,sort_keys=True))
