from cmath import exp
from math import pi,sqrt

TOL=1e-11
ALPHA=exp(-2j*pi/3)
V=(12+0j,12*ALPHA,12*ALPHA**2)
Z=3+4j

def near(a,b):
    assert abs(a-b)<TOL,(a,b)

def vector_near(a,b):
    assert len(a)==len(b)
    for x,y in zip(a,b):near(x,y)

def cyclic_voltage(u):
    return tuple(u[j]-u[(j+1)%3] for j in range(3))


def delta_line(i_branch):
    return tuple(i_branch[j]-i_branch[(j-1)%3] for j in range(3))


def phase_power(v,i):
    return sum(x*y.conjugate() for x,y in zip(v,i))


def potentials_for_lines(line):
    # Gauge: average node potential is zero. Line tuple is AB, BC, CA.
    ab,bc,ca=line
    if abs(ab+bc+ca)>TOL:
        raise ValueError("line differences violate cyclic sum")
    c=-(2*bc+ab)/3
    return c+bc+ab,c+bc,c


def star_floating(source,z):
    y=tuple(1/x for x in z)
    neutral=sum(v*a for v,a in zip(source,y))/sum(y)
    return neutral,tuple((v-neutral)*a for v,a in zip(source,y))


def time_average_power(v,i):
    n=120
    return sum(2*(a*e).real*(b*e).real for k in range(n)
               for e in (exp(2j*pi*k/n),) for a,b in zip(v,i))/n


def delta_internal(e,z):
    i=-sum(e)/sum(z)
    return tuple(a+b*i for a,b in zip(e,z)),i


def line_dc_y(r_a,r_b):
    return r_a+r_b


def line_dc_delta(r_ab,r_bc,r_ca):
    longer=r_bc+r_ca
    return r_ab*longer/(r_ab+longer)


def report():
    i=tuple(v/Z for v in V)
    print("RMS phasors: phase voltage, Y line voltage, branch current, delta line current")
    for row in zip(V,cyclic_voltage(V),i,delta_line(i)):
        print(" ".join(f"{x.real:+.6f}{x.imag:+.6f}j" for x in row))
    print("Same branch RMS -> equal complex power:",phase_power(V,i))
    print("Floating star midpoint and line current:",star_floating(V,(3,6,6)))
    print("Ideal isolated delta terminal differences and loop current:",delta_internal((3,3,3),(3,3,3)))
    print("DC port resistance, Y and delta:",line_dc_y(3,3),line_dc_delta(3,3,3))


def test():
    i=tuple(v/Z for v in V)
    vl=cyclic_voltage(V)
    il=delta_line(i)
    for a,b in zip(vl,V):
        near(a/b,sqrt(3)*exp(1j*pi/6))
    for a,b in zip(il,i):
        near(a/b,sqrt(3)*exp(-1j*pi/6))
    near(sum(il),0)
    near(sum(vl),0)
    near(phase_power(V,i),51.84+69.12j)
    near(phase_power(potentials_for_lines(V),il),phase_power(V,i))
    near(phase_power(V,i),time_average_power(V,i)+69.12j)
    vector_near(cyclic_voltage(tuple(v+3+4j for v in V)),vl)
    vector_near(delta_line(tuple(x+3+4j for x in i)),il)
    ys,yi=star_floating(V,(3,6,6))
    near(ys,3)
    vector_near(yi,(3,-1.5-1j*sqrt(3),-1.5+1j*sqrt(3)))
    near(sum(yi),0)
    near(abs(yi[1]),sqrt(5.25))
    test_v=tuple(v/sqrt(3) for v in V)
    sv=phase_power(test_v,tuple(v/Z for v in test_v))
    dv=phase_power(cyclic_voltage(test_v),tuple(v/Z for v in cyclic_voltage(test_v)))
    near(sv,17.28+23.04j)
    near(dv,3*sv)
    near(abs(delta_line((1,0,0))[0]),1)
    near(abs(delta_line((1,0,0))[2]),0)
    all_zero,c=delta_internal((3,3,3),(3,3,3))
    near(c,-1)
    vector_near(all_zero,(0,0,0))
    near(sum(3*abs(c)**2 for _ in range(3)),9)
    near(line_dc_y(3,3),6)
    near(line_dc_delta(3,3,3),2)
    opposite=tuple(v.conjugate() for v in V)
    for a,b in zip(cyclic_voltage(opposite),opposite):
        near(a/b,sqrt(3)*exp(-1j*pi/6))
    i_opp=tuple(v/Z for v in opposite)
    for a,b in zip(delta_line(i_opp),i_opp):
        near(a/b,sqrt(3)*exp(1j*pi/6))
    for k in range(120):
        e=exp(2j*pi*k/120)
        near(sum(2*(a*e).real*(b*e).real for a,b in zip(V,i)),51.84)
    nodes=(2-1j,4+9j,-5+1j)
    arbitrary_i=(4j,2+1j,-1-2j)
    near(phase_power(nodes,delta_line(arbitrary_i)),phase_power(cyclic_voltage(nodes),arbitrary_i))
    print("PASS | phase and line, winding power, isolated neutral, internal circulation and DC port")


if __name__=="__main__":
    test()
    report()
