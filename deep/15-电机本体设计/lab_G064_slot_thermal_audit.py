"""Paper-only slot allocation and thermal path examples, no process instructions."""
from fractions import Fraction as F
from dataclasses import dataclass

@dataclass(frozen=True)
class Case:
    label:str
    copper:F
    liner:F
    void_or_resin:F
    source:F
    series:tuple
    secondary:F
    declared:bool

AREA=F(12)
RESERVE=F(1)
TOY_TEMPERATURE_BOUND=F(3)
FILL_FLOOR=F(1,2)

CASES=(
    Case('A',F(7),F(2),F(2),F(2),(F(2),F(2)),F(4),True),
    Case('B',F(6),F(3),F(2),F(2),(F(1,2),F(1)),F(3),True),
    Case('C',F(6),F(3),F(2),F(2),(F(1,2),F(1)),F(3),False),
)

def math_rows(c):
    occ=c.copper+c.liner+c.void_or_resin
    fit=(occ+RESERVE<=AREA)
    k=c.copper/AREA
    r=sum(c.series)
    eq=1/(1/r+1/c.secondary)
    y=eq*c.source
    # Independent series-flow unknown q1 from matching branch temperature drops.
    q1=c.source*c.secondary/(r+c.secondary)
    q2=c.source-q1
    y_mid=q1*c.series[1]
    assert q1*c.series[0]+y_mid==q2*c.secondary==y
    return fit,k>=FILL_FLOOR,y<=TOY_TEMPERATURE_BOUND,k,y

def main():
    rows=[math_rows(c) for c in CASES]
    assert rows==[(True,True,False,F(7,12),F(4)),
                  (True,True,True,F(1,2),F(2)),
                  (True,True,True,F(1,2),F(2))]
    statuses=['hold_missing' if not c.declared else
              ('synthetic_compatible' if all(row[:3]) else 'synthetic_conflict')
              for c,row in zip(CASES,rows)]
    assert statuses==['synthetic_conflict','synthetic_compatible','hold_missing']
    print('PASS: gross/fill ledger, nodal-vs-branch thermal closure, missing-field status')
    for c,row,status in zip(CASES,rows,statuses):
        print(c.label,row[3],row[4],status)
    print('No actual slot, wire, impregnation procedure, test, rating or approval.')

if __name__=='__main__':
    main()
