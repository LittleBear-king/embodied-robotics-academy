"""Synthetic branch arithmetic, no physical winding or rated design."""
from fractions import Fraction as F


def series(coils):
    # (turn count, sign, R, common-emf unit). Only a coherent classroom phasor.
    return sum(n*s*e for n,s,r,e in coils), sum(r for n,s,r,e in coils)


def branch_currents(voltage, branches):
    return [(voltage-e)/r for e,r in branches]


def terminal_voltage(total_i, branches):
    conductance = sum(F(1,r) for e,r in branches)
    return (total_i+sum(F(e,r) for e,r in branches))/conductance


pairs = ((20,1,2,1), (20,1,2,1))
coherent = series(pairs)
opposed = series((pairs[0], (20,-1,2,1)))
assert coherent == (40,4) and opposed == (0,4)
print("PASS 1 | reversal cancels induced voltage, not resistance or wire")

branches = (coherent,coherent)
v=terminal_voltage(F(4),branches)
assert v==48 and branch_currents(v,branches)==[2,2]
assert sum(i*i*r for i,(e,r) in zip(branch_currents(v,branches),branches))==32
v=terminal_voltage(F(4),((40,4),(40,6)))
assert v==F(248,5)
assert branch_currents(v,((40,4),(40,6)))==[F(12,5),F(8,5)]
print("PASS 2 | matching branches divide evenly, unequal resistance splits 12:8")

branches=((40,4),(38,4))
v=terminal_voltage(F(0),branches)
i=branch_currents(v,branches)
assert v==39 and i==[F(-1,4),F(1,4)] and sum(i)==0
assert sum(i0*i0*r for i0,(e,r) in zip(i,branches))==F(1,2)
print("PASS 3 | zero terminal current can hide balanced circulating branch currents")

# Paper bound based on rectangular projected area, not a packing or winding proof.
slot = 12
turn_sides = 40
wire_outer_area = F(6,25)  # synthetic unit area
insulation_allowance = 2
assert turn_sides*wire_outer_area == F(48,5)
assert turn_sides*wire_outer_area + insulation_allowance < slot
assert (turn_sides+1)*wire_outer_area + insulation_allowance < slot
print("PASS 4 | area alone passes, cannot certify path, bending or tolerances")
