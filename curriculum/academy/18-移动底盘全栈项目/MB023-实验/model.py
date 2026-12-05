import json
from fractions import Fraction as Q
from pathlib import Path

def summarize(segments,alpha,covered=True):
    if not covered or not segments or alpha is None:
        return 'uncovered',None
    if any(row is None or any(v is None for v in row) for row in segments):
        return 'uncovered',None
    alpha=Q(alpha)
    if not 0<alpha<1 or any(type(t) is not int or t<=0 for t,_ in segments):
        return 'invalid_contract',None
    rows=[(t,Q(i)) for t,i in segments]
    t=sum(d for d,_ in rows)
    charge=sum(d*i for d,i in rows)
    i2t=sum(d*i*i for d,i in rows)
    peak=max(abs(i) for _,i in rows)
    h,hmax=Q(0),Q(0)
    for d,i in rows:
        a=alpha**d
        h=a*h+(1-a)*i*i
        hmax=max(hmax,h)
    return 'paper_proxy_only',(t,peak,charge/t,i2t/t,i2t,hmax,h)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for name,args in data.items():
        status,val=summarize(*args)
        out[name]={'status':status,'summary':None if val is None else list(map(str,val))}
    print(json.dumps({'cases':out,'real_continuous_torque_established':False,'hardware_run':False},sort_keys=True))
if __name__=='__main__':
    main()
