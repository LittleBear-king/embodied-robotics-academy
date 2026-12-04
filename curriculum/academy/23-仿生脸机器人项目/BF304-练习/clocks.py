"""Integer-clock offline toy reference; no OS scheduling or physical model claims."""
import json
def run(drop_at=91, host_period=10, inner_period=2, ttl=24):
    q=0; target=0; stamp=None; samples=[]; faults=[]
    for t in range(0,161):
        if t%host_period==0 and t<drop_at: target,stamp=60,t
        if t%inner_period==0:
            expired=stamp is None or t-stamp>=ttl
            if expired:
                faults.append(t)
                # hold last measured position; simulation of one possible policy
                target=q
            q+=max(-1,min(1,target-q))
            samples.append((t,q,expired))
    return samples,faults
def verify():
    a,f=run()
    assert f[0]==114 and a[57]==(114,57,True)
    assert all(q==57 for t,q,e in a if t>=114)
    b,g=run(inner_period=4)
    assert g[0]==116 and b[-1][1]==29
    c,h=run(drop_at=0)
    assert all(q==0 and e for t,q,e in c)
    d,j=run(drop_at=201)
    assert not j and d[-1][1]==60
    return {'last_command_ms':90,'nominal_timeout_ms':114,'coarse_timeout_ms':116,
            'nominal_hold_units':57,'coarse_hold_units':29,'trials':4}
if __name__=='__main__': print(json.dumps(verify(),indent=2))
