"""Synthetic balanced sinusoidal constant conversions, no hardware interface."""
from math import tau, sin, sqrt, isclose, pi

KE_PHASE_PEAK=0.4
OMEGA_M=5.0
I_PHASE_PEAK=3.0
GEAR=5.0
ETA=0.8
SHIFTS=(0,-tau/3,tau/3)


def sample(w, ipk, advance=0.0, n=720):
    angles=(tau*j/n for j in range(n))
    rows=[]
    for x in angles:
        e=tuple(KE_PHASE_PEAK*w*sin(x+d) for d in SHIFTS)
        i=tuple(ipk*sin(x+d-advance) for d in SHIFTS)
        p=sum(a*b for a,b in zip(e,i))
        rows.append((e,i,p))
    return rows


def rms(data):
    return sqrt(sum(x*x for x in data)/len(data))


def close(a,b):
    return isclose(a,b,rel_tol=1e-11,abs_tol=1e-11)


def verify():
    # Independently: instantaneous three-phase power; balanced star current contract.
    rows=sample(OMEGA_M,I_PHASE_PEAK)
    epk=max(e[0] for e,_,_ in rows)
    er=rms([e[0] for e,_,_ in rows])
    elr=rms([e[0]-e[1] for e,_,_ in rows])
    ir=rms([i[0] for _,i,_ in rows])
    p=sum(z for _,_,z in rows)/len(rows)
    t=p/OMEGA_M
    assert all(close(z,p) for _,_,z in rows)
    assert close(epk,2) and close(er,sqrt(2)) and close(elr,sqrt(6))
    assert close(ir,3/sqrt(2)) and close(p,9) and close(t,1.8)
    # Independent phasor / RMS convention and same-axis conversion.
    k_e_line=KE_PHASE_PEAK*sqrt(3/2)
    k_t_peak=1.5*KE_PHASE_PEAK
    k_t_rms=sqrt(2)*k_t_peak
    assert close(elr/OMEGA_M,k_e_line)
    assert close(t/I_PHASE_PEAK,k_t_peak) and close(t/ir,k_t_rms)
    assert close(k_t_rms/k_e_line,sqrt(3))
    # Single equivalent power-conjugate convention, not a physical wire RMS.
    iu=sqrt(1.5)*I_PHASE_PEAK
    eu=sqrt(1.5)*epk
    assert close(eu*iu,p) and close(eu/OMEGA_M,t/iu)
    # Rpm/V on exactly the same line-RMS denominator only.
    kv=(60/tau)/k_e_line
    assert close(60/(tau*kv),k_e_line)
    pout=ETA*p
    wo=OMEGA_M/GEAR
    to=pout/wo
    assert close(to,ETA*GEAR*t)
    assert close(elr/wo,GEAR*k_e_line)
    reverse=sample(-OMEGA_M,I_PHASE_PEAK)
    assert all(close(q[2],-p) for q in reverse)
    lag=sample(OMEGA_M,I_PHASE_PEAK,pi/3)
    assert all(close(q[2],p/2) for q in lag)
    orthogonal=sample(OMEGA_M,I_PHASE_PEAK,pi/2)
    assert all(close(q[2],0) for q in orthogonal)
    assert all(close(q[2],0) for q in sample(0,I_PHASE_PEAK))
    return epk,er,elr,ir,p,t,k_e_line,k_t_peak,k_t_rms,kv,to,wo


if __name__=="__main__":
    labels=("E_phase_peak","E_phase_rms","E_line_rms","I_line_rms_star",
            "P_em","T_em","Ke_line_RMS_mech","Kt_phase_peak","Kt_line_RMS_star",
            "Kv_same_voltage_only","T_output_forward","omega_output")
    print("PASS: waveform energy, phasor scaling, conjugate pair, direction, and gear accounting")
    for k,v in zip(labels,verify()):
        print(k,f"{v:.8f}")
    print("TEACHING ONLY: no actual motor specification, rated quantity, or fitment approval.")
