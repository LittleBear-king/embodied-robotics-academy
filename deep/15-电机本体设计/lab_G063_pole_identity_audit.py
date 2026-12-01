"""Paper-only synthetic polarity, flux bands and identity audit, not an assembly procedure."""
from dataclasses import dataclass, replace
from fractions import Fraction as F

@dataclass(frozen=True)
class Part:
    serial:str
    lot:str
    s:int
    mag:F

EXPECTED=[Part(f'p{i}',('alpha' if i<3 else 'beta'),(-1)**i,F(7+2*i,10))
          for i in range(6)]

def audit(observed, origin_known=True):
    assert len(observed)==len(EXPECTED)
    faults=set()
    witnessed=set()
    for i,seen in enumerate(observed):
        if seen is None:
            faults.add('unknown')
            continue
        if seen.serial in witnessed:
            faults.add('duplicate')
        witnessed.add(seen.serial)
        key=EXPECTED[i] if origin_known else next((e for e in EXPECTED if e.serial==seen.serial),None)
        if key is None:
            faults.add('unknown')
            continue
        if seen.serial!=key.serial:
            faults.add('position_identity')
        rec=next((e for e in EXPECTED if e.serial==seen.serial),None)
        if rec is None:
            faults.add('unknown')
        else:
            if seen.lot!=rec.lot:
                faults.add('lot_identity')
            if abs(seen.mag-rec.mag)>F(1,40):
                faults.add('magnitude_by_identity')
        if origin_known and seen.s!=key.s:
            faults.add('anchored_polarity')
    if not origin_known:
        faults.add('origin_unknown')
    if all(x is not None for x in observed):
        if any(a.s*b.s != -1 for a,b in zip(observed,observed[1:]+observed[:1])):
            faults.add('cyclic_alternation')
    return faults

def main():
    assert audit(EXPECTED)==set()
    rot=EXPECTED[2:]+EXPECTED[:2]
    assert audit(rot)=={'position_identity'}
    assert audit(rot,origin_known=False)=={'origin_unknown'}
    reverse=EXPECTED[::-1]
    assert audit(reverse)=={'position_identity','anchored_polarity'}
    for idx,change,expect in [
        (0,{'s':-1},{'anchored_polarity','cyclic_alternation'}),
        (2,{'lot':'beta'},{'lot_identity'}),
        (3,{'mag':EXPECTED[3].mag+F(1,10)},{'magnitude_by_identity'}),
    ]:
        trial=EXPECTED.copy()
        trial[idx]=replace(trial[idx],**change)
        assert audit(trial)==expect
    dup=EXPECTED.copy(); dup[2]=dup[0]
    assert audit(dup)=={'duplicate','position_identity'}
    absent=EXPECTED.copy(); absent[0]=None
    assert audit(absent)=={'unknown'}
    print('PASS: cyclic/anchored checks, unseen origin, unique ID, lot mismatch, unknown entry')
    print('Toy manifest only; no magnet handling, assembly tolerance, test or production approval.')

if __name__=='__main__':
    main()
