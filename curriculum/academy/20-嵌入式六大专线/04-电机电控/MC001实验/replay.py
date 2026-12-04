"""Synthetic, offline, one joint. Positive efficiency for forward motoring only."""
from dataclasses import dataclass,replace
import math, csv,sys
@dataclass(frozen=True)
class Request:
    source:str; epoch:int; seq:int; issued:int; ttl:int; torque:float
class Bench:
    def __init__(self):
        self.latest={}; self.seq={}; self.i=0.; self.volt=0.; self.vtag=None
    def submit(self,r,t):
        if r.source not in ('policy','operator') or r.epoch!=1: return 'identity'
        if not math.isfinite(r.torque): return 'invalid'
        if r.seq<=self.seq.get(r.source,-1): return 'replay'
        if not (r.issued<=t<r.issued+r.ttl): return 'time'
        self.latest[r.source]=r; self.seq[r.source]=r.seq; return 'ok'
    def tick(self,t,enabled=True):
        # Apply previous interval's voltage, then sample; no physical measurements.
        a=math.exp(-.001*.5/.002)
        self.i=a*self.i+(1-a)*self.volt/.5
        prior=self.vtag
        active=next((r for s in ('operator','policy') if (r:=self.latest.get(s)) and r.issued<=t<r.issued+r.ttl),None)
        tag=f'{active.source}:1:{active.seq}' if active else '-'
        req=active.torque if active else 0.
        if enabled and active:
            ireq=req/(4*.8*.05); iref=max(-1.,min(1.,ireq))
            vfree=.5*iref+1.2*(iref-self.i); voltage=max(-.7,min(.7,vfree))
            status='track'
        else:
            ireq=iref=vfree=voltage=0.; status='inhibit' if not enabled else 'expired'
        self.volt=voltage; self.vtag=tag if status=='track' else '-'
        return dict(t_ms=t,selected=tag,requested_Nm=req,status=status,iq_unlimited=ireq,
                    iq_ref=iref,observation_parent=prior or '-',iq_synthetic=self.i,
                    v_unlimited=vfree,v_applied=voltage)
def run():
    b=Bench(); base=Request('policy',1,1,0,7,.32)
    assert b.submit(base,0)=='ok'
    assert b.submit(base,0)=='replay'
    assert b.submit(replace(base,seq=2,torque=float('nan')),0)=='invalid'
    assert b.submit(replace(base,seq=2,issued=2),0)=='time'
    assert b.submit(replace(base,epoch=2,seq=2),0)=='identity'
    result=[]
    for t in range(10):
        if t==2: assert b.submit(Request('operator',1,1,2,2,-.08),2)=='ok'
        result.append(b.tick(t,t!=5))
    assert result[0]['iq_ref']==1 and result[0]['v_applied']==.7 and result[0]['iq_synthetic']==0
    assert result[2]['selected'].startswith('operator') and result[2]['observation_parent'].startswith('policy')
    assert result[2]['iq_synthetic']>0 and result[2]['iq_ref']<0
    assert result[4]['selected'].startswith('policy') and result[5]['status']=='inhibit'
    assert result[7]['status']=='expired' and result[7]['selected']=='-' and result[7]['iq_synthetic']!=0
    assert abs(result[-1]['iq_synthetic'])<abs(result[-2]['iq_synthetic'])
    return result
if __name__=='__main__':
    rows=run(); w=csv.DictWriter(sys.stdout,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
