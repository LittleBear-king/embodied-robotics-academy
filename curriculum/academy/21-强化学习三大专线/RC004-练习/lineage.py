"""Offline synthetic lineage audit. Python standard library only."""
from dataclasses import dataclass, replace
from fractions import Fraction

@dataclass(frozen=True)
class Item:
    role: str
    source: str
    episode: str
    raw_group: str
    split: str
    available: int
    decide: int
    value: int

AUTHORITATIVE = {'observation':'encoder_online','action':'expert_command'}
def validate(items):
    groups, episodes, fields = {}, {}, {}
    for r in items:
        if r.role not in AUTHORITATIVE or AUTHORITATIVE[r.role] != r.source:
            raise ValueError('role/source')
        if r.split not in {'train','holdout'} or not r.raw_group or not r.episode:
            raise ValueError('identity')
        if groups.setdefault(r.raw_group,r.split)!=r.split:
            raise ValueError('source crosses splits')
        if episodes.setdefault(r.episode,(r.raw_group,r.split))!=(r.raw_group,r.split):
            raise ValueError('episode mismatch')
        if r.role=='observation' and r.available>r.decide:
            raise ValueError('future input')
        key=(r.episode,r.decide)
        bucket=fields.setdefault(key,{})
        if r.role in bucket:
            raise ValueError('duplicate field')
        bucket[r.role]=r.value
    if any(b.keys()!=AUTHORITATIVE.keys() for b in fields.values()):
        raise ValueError('incomplete pair')
    return fields

def baseline(rows, channel):
    return Fraction(sum(abs(r[channel]-r['action']) for r in rows),len(rows))

def main():
    a=Item('observation','encoder_online','run_a','session_a','train',10,11,1)
    b=Item('action','expert_command','run_a','session_a','train',12,11,4)
    c=replace(a,episode='run_b',raw_group='session_b',split='holdout',value=-1)
    d=replace(b,episode='run_b',raw_group='session_b',split='holdout',value=-4)
    assert len(validate([a,b,c,d]))==2
    cases=[([replace(a,available=12),b],'future input'),
           ([a,replace(b,source='motor_feedback')],'role/source'),
           ([a,b,replace(c,raw_group='session_a'),d],'source crosses splits'),
           ([a,a,b],'duplicate field'),([b],'incomplete pair')]
    for rows,why in cases:
        try: validate(rows)
        except ValueError as err: assert str(err)==why
        else: raise AssertionError(why)
    rows=[{'observation':1,'action':4,'next_feedback':4},
          {'observation':-1,'action':-4,'next_feedback':-4}]
    assert baseline(rows,'observation')==3
    assert baseline(rows,'next_feedback')==0
    print('valid pairs=2; causal MAE=3; illegal future baseline MAE=0; 5 negative controls passed')
if __name__=='__main__': main()
