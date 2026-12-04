"""Synthetic failure retention and route-by-use with outcome-independent splits."""
from dataclasses import dataclass,replace
from collections import Counter
@dataclass(frozen=True)
class Run:
    ident:str; source:str; split:str; outcome:str
    sensor_ok:bool=True; intervention:bool=False; expert_recovery:bool=False
    success_evidence:bool=False

def route(rows):
    ids,groups,out=set(),{},{}
    for r in rows:
        if r.ident in ids: raise ValueError('duplicate')
        ids.add(r.ident)
        if groups.setdefault(r.source,r.split)!=r.split: raise ValueError('source leakage')
        if r.outcome not in {'success','fail','unknown'}: raise ValueError('outcome')
        if r.outcome=='success' and not r.success_evidence: raise ValueError('unproven success')
        uses={'archive'}
        if not r.sensor_ok or r.outcome=='unknown': uses.add('triage')
        if r.sensor_ok and not r.intervention and r.outcome in {'success','fail'}:
            uses.add('detector')
            if r.outcome=='success': uses.add('cloning')
            if r.outcome=='fail' and r.expert_recovery: uses.add('recovery_review')
        if r.intervention: uses.add('takeover_review')
        out[r.ident]=uses
    return out

def main():
    a=Run('a','boot0','train','success',success_evidence=True)
    rows=[a, Run('b','boot0','train','fail'),Run('c','boot1','test','fail',expert_recovery=True),
          Run('d','boot1','test','unknown'),Run('e','boot1','test','fail',intervention=True),
          Run('f','boot1','test','fail',sensor_ok=False)]
    r=route(rows)
    assert Counter(u for uses in r.values() for u in uses)=={
        'archive':6,'cloning':1,'detector':3,'recovery_review':1,'triage':2,'takeover_review':1}
    assert route(rows[::-1])==r
    assert not any('cloning'in r[x] for x in 'bcdef')
    assert sum(x.outcome=='fail' for x in rows)==4
    for bad,why in [(rows+[a],'duplicate'),
                    (rows+[replace(a,ident='x',split='test')],'source leakage'),
                    ([replace(a,success_evidence=False)],'unproven success')]:
        try: route(bad)
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('archive=6; failed=4; positive cloning=1; detector=3; recovery candidates=1; 3 negatives passed')
if __name__=='__main__': main()
