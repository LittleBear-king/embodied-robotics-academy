"""Paper-only ideal-ratio inertia; exact rational arithmetic; no external I/O."""
from itertools import product
from fractions import Fraction as Q

def refer(jmotor, jload, n):
    if any(x is None for x in (jmotor,jload,n)):
        return 'UNKNOWN'
    if min(jmotor,jload)<0 or n==0:
        return 'INVALID'
    jmotor,jload,n=map(Q,(jmotor,jload,n))
    return jmotor+jload/n**2,jload+jmotor*n**2

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

eq(refer(2,72,6),(4,144))
eq(refer(2,72,-6),(4,144))
eq(refer(2,72,Q(1,6)),(2594,Q(1297,18)))
eq(refer(2,None,6),'UNKNOWN')
eq(refer(2,72,0),'INVALID')
eq(refer(-1,72,6),'INVALID')
eq(refer(0,0,6),(0,0))

# Independent power/torque map under a virtual acceleration; no kinetic-energy formula.
count=0
for jm,jl,n,a in product(range(5),range(7),
        (Q(-6),Q(-2),Q(-1,2),Q(1,2),Q(1),Q(2),Q(6)),
        (Q(-7),Q(-1),Q(1),Q(7))):
    ml,ll=refer(jm,jl,n)
    alpha_m=a
    alpha_l=alpha_m/n
    rotor_torque=jm*alpha_m
    load_torque=jl*alpha_l
    input_torque=rotor_torque+load_torque/n
    output_generalized_torque=rotor_torque*n+load_torque
    eq(input_torque/alpha_m,ml)
    eq(output_generalized_torque/alpha_l,ll)
    eq(input_torque*Q(n),output_generalized_torque)
    count+=1
print(f'MC084: {count} exact independent torque cases; equivalent inertia 4/144 by reference shaft')
