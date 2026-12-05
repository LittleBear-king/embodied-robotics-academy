import json
from pathlib import Path

def compare(a,b,limits,qualified=True):
    if not qualified or a is None or b is None or any(x is None for x in (*a,*b)):
        return 'uncovered',None
    src0,boot0,gen0,rev0,mod0,clock0,seq0,c0=a
    src1,boot1,gen1,rev1,mod1,clock1,seq1,c1=b
    if not all(type(n) is int for n in (mod0,mod1,seq0,seq1,c0,c1)) or min(mod0,mod1)<2 or not 0<=c0<mod0 or not 0<=c1<mod1:
        return 'invalid_frame',None
    if src0!=src1:
        return 'different_stream',None
    if boot0!=boot1:
        return 'different_boot',None
    if gen0!=gen1:
        return 'counter_reinitialized',None
    if (rev0,mod0,clock0)!=(rev1,mod1,clock1):
        return 'incomparable_definition',None
    if seq1<=seq0:
        return ('out_of_order' if seq1<seq0 else 'duplicate' if c0==c1 else 'sequence_conflict'),None
    if limits is None or None in limits:
        return 'missing_bound',None
    lo,hi=limits
    if type(lo) is not int or type(hi) is not int or lo>hi:
        return 'invalid_bound',None
    period=mod0
    r=(c1-c0)%period
    k0=-((r-lo)//period)
    k1=(hi-r)//period
    count=max(0,k1-k0+1)
    if count==1:
        return 'unique_within_bound',(r,count,r+k0*period)
    return ('no_candidate' if count==0 else 'ambiguous'),(r,count,None)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for name,args in data.items():
        s,v=compare(*args)
        out[name]={'status':s,'values':v}
    print(json.dumps({'cases':out,'real_device_used':False,'real_position_established':False},sort_keys=True))
if __name__=='__main__':
    main()
