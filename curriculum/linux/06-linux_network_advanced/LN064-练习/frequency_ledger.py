"""Synthetic tick labels only; no clock, tracing, network, or devices."""
from itertools import product

def scan(n, stride, phase, service, cap, flags):
    staged=[]; selected=[]; lost=[]; delivered=[]
    for t in range(n):
        if t%stride==phase:
            selected.append(t)
            if len(staged)<cap: staged.append(t)
            else: lost.append(t)
        if (t+1)%service==0:
            delivered.extend(staged)
            staged=[]
    return (tuple(selected),tuple(delivered),tuple(lost),tuple(staged),
            sum(flags[t] for t in delivered),2*len(selected)+len(delivered))

def reference(n,stride,phase,service,cap,flags):
    chosen=tuple(range(phase,n,stride))
    windows=[tuple(k for k in chosen if low<=k<low+service)
             for low in range(0,n,service)]
    arrived=[]; denied=[]; pending=[]
    for i,group in enumerate(windows,1):
        accepted=group[:cap]
        (arrived if i*service<=n else pending).extend(accepted)
        denied.extend(group[cap:])
    return chosen,tuple(arrived),tuple(denied),tuple(pending),sum(
        flags[k] for k in arrived),sum(2+(k in arrived) for k in chosen)

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    flags=tuple(i%3==1 for i in range(12))
    high=scan(12,1,0,3,1,flags)
    low=scan(12,3,1,3,1,flags)
    fixed=[
        ('high',high,(tuple(range(12)),(0,3,6,9),(1,2,4,5,7,8,10,11),(),0,28)),
        ('low',low,((1,4,7,10),(1,4,7,10),(),(),4,12)),
        ('same sampling plan different phase',scan(12,3,0,3,1,flags)[4],0),
        ('tail is not loss',scan(2,1,0,3,2,flags[:2]),((0,1),(),(),(0,1),0,4)),
        ('capacity zero',scan(2,1,0,1,0,flags[:2]),((0,1),(),(0,1),(),0,4)),
        ('includes drain point',scan(3,4,2,3,1,flags[:3])[:4],((2,),(2,),(),())),
    ]
    for t in fixed: check(*t)
    n=0
    for length,stride,drain,capacity in product(range(1,10),range(1,5),range(1,5),range(4)):
        for phase in range(stride):
            values=tuple(t%3==1 for t in range(length))
            v=(length,stride,phase,drain,capacity,values)
            check(v,scan(*v),reference(*v)); n+=1
    print('LN064 synthetic observation frequency')
    print(f'fixed={len(fixed)} calendar_grid={n}')
    print('dense selected12 delivered4 lost8 positive0 cost28; spaced selected4 delivered4 lost0 positive4 cost12')
    print('same spaced stride with phase0 gives positive0; pending tail is separate')

if __name__=='__main__': main()
