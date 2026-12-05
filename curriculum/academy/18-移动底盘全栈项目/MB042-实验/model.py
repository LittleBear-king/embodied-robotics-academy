from fractions import Fraction as F
from pathlib import Path
import json

def replay(rows, *, lo=F(1,4), hi=F(2), kp=F(2), ki=F(1,2)):
    if not 0<lo<=hi: raise ValueError('step bounds')
    seen=set()
    anchor=None
    I=F(0)
    for era,t,e,bridge in rows:
        if type(bridge) is not bool or not isinstance(era,str) or not era:
            raise ValueError('metadata')
        t,e=F(t),F(e)
        dt=None
        output=None
        if anchor is None or era!=anchor[0]:
            if era in seen:
                mode='older_era'
            else:
                seen.add(era)
                anchor=(era,t,e)
                I=F(0)
                mode='anchor'
        else:
            _,b,p=anchor
            dt=t-b
            if dt<=0 or dt<lo:
                mode='order_or_short'
            elif not bridge or dt>hi:
                mode='gap'
                anchor=(era,t,e)
            else:
                mode='integrated'
                I+=ki*p*dt
                output=kp*e+I
                anchor=(era,t,e)
        yield era,t,mode,dt,I,output

if __name__=='__main__':
    cases=json.loads(Path(__file__).with_name('cases.json').read_text())
    for k,rs in cases.items():
        print(k)
        for row in replay(rs):
            print(','.join(str(v) if v is not None else '-' for v in row))
