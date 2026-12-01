"""Dimensionless 1-D manufactured diffusion analog for a handoff package."""
from fractions import Fraction as F

FAMILY={
    'id':'G050-v1',
    'domain':(F(0),F(1)),
    'interface':F(1,2),
    'material_left':F(1),
    'material_right':F(2),
    'boundary_values':(F(0),F(0)),
    'source':F(2),
    'mesh_nodes_interval_counts':(4,8,16,32),
}

def reference(x):
    k=FAMILY
    s=k['interface']
    q0=F(5,6)
    if x<=s:
        return q0*x-x*x
    return F(1,6)+(q0*(x-s)-(x*x-s*s))/2

def solve(n, wrong_interface=False):
    assert n>0 and n%2==0
    dx=F(1,n)
    # Piecewise linear Galerkin stiffness, constant load integrated exactly.
    a=[(F(1) if e<n//2 else F(2))/dx for e in range(n)]
    if wrong_interface:
        a=[1/dx]*n
    diag=[a[i]+a[i+1] for i in range(n-1)]
    rhs=[FAMILY['source']*dx for _ in diag]
    sub=[-a[i+1] for i in range(n-2)]
    for i in range(1,n-1):
        multiplier=sub[i-1]/diag[i-1]
        diag[i]-=multiplier*sub[i-1]
        rhs[i]-=multiplier*rhs[i-1]
    x=[F(0)]*(n+1)
    for i in reversed(range(n-1)):
        x[i+1]=(rhs[i]-(sub[i]*x[i+2] if i<n-2 else 0))/diag[i]
    energy=sum(c*(b-l)**2 for c,l,b in zip(a,x,x[1:]))
    work=FAMILY['source']*dx*sum(x[1:-1])
    return x,energy,work

def main():
    # Independent continuity/integration witness: (5/6-2x)/nu integrated on halves.
    assert reference(F(0))==reference(F(1))==0
    assert reference(F(1,2))==F(1,6)
    assert F(5,6)-1==F(-1,6)==2*(F(5,12)-F(1,2))
    exact_energy=F(11,48) # integral of (5/6-2x)^2 / nu over two halves
    prev=None
    for n in FAMILY['mesh_nodes_interval_counts']:
        xs,e,w=solve(n)
        assert all(y==reference(F(i,n)) for i,y in enumerate(xs))
        assert e==w
        err=exact_energy-e
        assert err==F(1,4*n*n)
        if prev is not None:
            assert prev==4*err
        prev=err
        print(n,'elements | exact nodal equality | energy error:',err)
    wrong,e,w=solve(8,wrong_interface=True)
    assert e==w and wrong[4]!=reference(F(1,2))
    print('PASS: nodal reference, flux continuity, quadratic energy convergence, wrong-material witness')
    print('Synthetic 1-D analog only; not an electromagnetic product model or approval.')

if __name__=='__main__':
    main()
