"""Synthetic steady-speed period replay, no product or hardware input."""
from dataclasses import dataclass
from math import tau, sin, cos, sqrt, pi, isclose
import cmath


@dataclass(frozen=True)
class Harmonic:
    h: int
    phi_peak: float
    k_w: float
    phase: float


TERMS = (Harmonic(1, .050, .90, .2),
         Harmonic(3, .009, .60, -.4),
         Harmonic(5, .004, .40, .7),
         Harmonic(7, .002, .50, -.25))
N_EFFECTIVE = 2  # deliberately a toy factor outside k_w
DC = .006
SPEED = 8.     # toy electrical angular speed, sign can be reversed


def linkage_peaks(terms=TERMS):
    return {t.h: N_EFFECTIVE*t.phi_peak*t.k_w for t in terms}


def linkage(theta, terms=TERMS, dc=DC):
    return dc + sum(n_effective(t)*cos(t.h*theta+t.phase) for t in terms)


def n_effective(t):
    return N_EFFECTIVE*t.phi_peak*t.k_w


def emf(theta, w=SPEED, terms=TERMS):
    return w*sum(t.h*n_effective(t)*sin(t.h*theta+t.phase) for t in terms)


def fd(theta, w=SPEED, dt=1e-6):
    return -(linkage(theta+w*dt)-linkage(theta-w*dt))/(2*dt)


def project(values, h):
    n = len(values)
    if not 0 <= h < (n+1)//2:
        raise ValueError("reference projection requires a non-aliased bin")
    result = sum(v*cmath.exp(-1j*tau*i*h/n) for i,v in enumerate(values))/n
    return result if h==0 else 2*result


def verify():
    n=256
    theta=[tau*i/n for i in range(n)]
    flux=[linkage(t) for t in theta]
    e=[emf(t) for t in theta]
    line=[emf(t)-emf(t-tau/3) for t in theta]
    assert abs(project(flux,0).real-DC)<1e-14 and abs(project(e,0))<1e-14
    for t in TERMS:
        c=project(flux,t.h)
        d=project(e,t.h)
        a=n_effective(t)
        assert abs(c-a*cmath.exp(1j*t.phase))<1e-13
        assert abs(d+1j*t.h*SPEED*c)<1e-13
        assert isclose(abs(d),a*t.h*SPEED,rel_tol=1e-12)
        assert abs(project(line,t.h)-d*(1-cmath.exp(-1j*t.h*tau/3)))<1e-13
    assert abs(project(line,3))<1e-13 and abs(project(line,1))>0
    assert max(abs(fd(t)-v) for t,v in zip(theta,e))<2e-9
    assert max(abs(fd(t,-SPEED)+v) for t,v in zip(theta,e))<2e-9
    assert max(abs(emf(t+tau)-v) for t,v in zip(theta,e))<2e-13
    assert max(abs(linkage(t+tau)-v) for t,v in zip(theta,flux))<2e-13
    assert all(emf(t,0)==0 for t in theta)
    assert max(abs(linkage(t)-linkage(t,dc=0)-DC) for t in theta)<1e-14
    fitted = [project(e,t.h) for t in TERMS]
    assert max(abs(sum((c*cmath.exp(1j*t.h*x)).real
                       for c,t in zip(fitted,TERMS))-got)
               for x,got in zip(theta,e)) < 1e-13
    predicted_rms=sqrt(sum((t.h*SPEED*n_effective(t))**2 for t in TERMS)/2)
    assert isclose(predicted_rms,sqrt(sum(v*v for v in e)/n),rel_tol=1e-12)
    flux_only=[cos(7*t) for t in [tau*i/8 for i in range(8)]]
    assert isclose(abs(project(flux_only,1)),1,abs_tol=1e-13)  # deliberate undersampling
    try:
        project(flux_only,7)
    except ValueError:
        pass
    else:
        raise AssertionError("aliased requested bin accepted")
    return flux,e,line,predicted_rms


if __name__ == "__main__":
    flux,e,line,rms=verify()
    print("PASS: signed derivative, periodicity, harmonic amplitudes, RMS, line cancellation, alias witness")
    for t in TERMS:
        print(t.h, "linkage peak", f"{abs(project(flux,t.h)):.5f}",
              "phase emf peak", f"{abs(project(e,t.h)):.5f}",
              "line example peak", f"{abs(project(line,t.h)):.5f}")
    print("phase example RMS", f"{rms:.8f}")
    print("TEACHING ONLY: no measured data, motor constant or physical approval.")
