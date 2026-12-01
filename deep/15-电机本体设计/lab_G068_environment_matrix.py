"""Paper-only mechanism and evidence matrix. No real process or qualification."""
from itertools import product

TARGET='v1'
REQUIRED={
    'surface_context':('material_ID','surface_ID','sample_environment'),
    'interface_context':('material_ID','surface_ID','interface_ID','sample_environment'),
    'combined_history':('sample_environment','time_pairing','combined_profile'),
}
BASE={k:('matched',TARGET) for keys in REQUIRED.values() for k in keys}

def cell(record, keys):
    states=[]
    for k in keys:
        state,scope=record.get(k,('unknown',None))
        states.append(state if scope==TARGET else 'unknown')
    if 'conflict' in states:
        return 'known_conflict'
    if all(x=='matched' for x in states):
        return 'paper_evidence_complete'
    return 'missing_or_wrong_scope'

def audit(record):
    return {name:cell(record,keys) for name,keys in REQUIRED.items()}

def overlaps(a,b,dt):
    assert len(a)==len(b)==len(dt)
    return sum(t for x,y,t in zip(a,b,dt) if x and y)

def main():
    assert set(audit(BASE).values())=={'paper_evidence_complete'}
    r=BASE|{'interface_ID':('conflict',TARGET),'combined_profile':('matched','different_scope')}
    assert audit(r)=={'surface_context':'paper_evidence_complete',
                      'interface_context':'known_conflict',
                      'combined_history':'missing_or_wrong_scope'}
    for history in product((0,1),repeat=4):
        a=(0,0,1,1); dt=(1,1,1,1)
        assert overlaps(a,history,dt)==len({j for j,x in enumerate(a) if x} &
                                        {j for j,y in enumerate(history) if y})
    early,late=(1,1,0,0),(0,0,1,1)
    assert sum(early)==sum(late) and overlaps(late,late,[1]*4)==2
    assert overlaps(late,early,[1]*4)==0
    print('PASS: scoped evidence matrix, missing vs conflict, identical marginals/different overlap')
    print('No actual material, environment test, treatment, chemical, safety or approval.')

if __name__=='__main__':
    main()
