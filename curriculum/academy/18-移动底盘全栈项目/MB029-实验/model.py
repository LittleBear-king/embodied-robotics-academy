import json
from fractions import Fraction as Q
from pathlib import Path

def run(a,b,k,s,display,r,x0,steps,covered=True):
    if not covered or any(v is None for v in (a,b,k,s,display,r,x0,steps)):
        return 'uncovered',None
    if s not in (-1,1) or display not in (-1,1) or type(steps) is not int or steps<1:
        return 'invalid_contract',None
    a,b,k,r,x=map(Q,(a,b,k,r,x0))
    if k<0:
        return 'invalid_contract',None
    lp=-b*k*s
    pole=a+lp
    sign=('counteracting' if lp<0 else 'reinforcing' if lp>0 else 'absent')
    mag=('shrinks' if abs(pole)<1 else 'neutral_magnitude' if abs(pole)==1 else 'grows')
    log=[]
    for _ in range(steps):
        y=s*x
        error=r-y
        u=k*error
        new=a*x+b*u
        log.append((x,y,display*y,error,u,new))
        x=new
    return 'paper_model',(sign,pole,mag,tuple(log))

def pack(x):
    if x is None:return None
    if isinstance(x,tuple):return [pack(y) for y in x]
    return str(x)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={name:pack(run(*args)) for name,args in data.items()}
    print(json.dumps({'cards':out,'real_hardware_used':False,'real_controller_approved':False},sort_keys=True))
if __name__=='__main__':
    main()
