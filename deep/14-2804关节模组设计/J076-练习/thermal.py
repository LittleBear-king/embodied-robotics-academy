"""J076 synthetic temperature accounting; never a machine limiter."""
from math import expm1, isfinite, log, exp
from pathlib import Path
from csv import DictReader
from io import StringIO


def positive(x, label):
    if not isfinite(x) or x <= 0:
        raise ValueError(label)
    return x


def identify_equally_spaced(t0, t1, t2, ambient, power, dt):
    positive(power, "power must be positive")
    positive(dt, "sample interval must be positive")
    if not all(map(isfinite, (t0,t1,t2,ambient))) or abs(t0-ambient) > 1e-9:
        raise ValueError("requires known equilibrium start")
    first, second = t1-t0, t2-t1
    # Paper teaching excitation guard, not a calibrated thermometer limit.
    if min(first,second) < 0.05:
        raise ValueError("insufficient excitation")
    alpha = second/first
    if not 0.05 < alpha < 0.95:
        raise ValueError("ill-conditioned or inconsistent step")
    tau = -dt/log(alpha)
    r = first / ((1-alpha)*power)
    return r, tau, tau/r


def step(temp, ambient, power, dt, resistance, tau):
    if not all(map(isfinite, (temp,ambient,power,dt))) or power < 0 or dt < 0:
        raise ValueError("invalid hold interval")
    positive(resistance, "thermal resistance must be positive")
    positive(tau, "time constant must be positive")
    weight = -expm1(-dt/tau)
    return temp + weight*(ambient+resistance*power-temp)


def replay(csv_text, initial, resistance, tau):
    rows = list(DictReader(StringIO(csv_text)))
    out = []
    state = initial
    time = 0.0
    for row in rows:
        values = [float(row[k]) for k in ("t0_s","t1_s","ambient_c","heat_w","observed_t1_c")]
        t0,t1,ambient,power,observed = values
        if not all(map(isfinite, values)) or t0 != time or t1 <= t0:
            raise ValueError("noncontiguous or invalid time bins")
        state = step(state, ambient, power, t1-t0, resistance, tau)
        return_point = (t1, state, observed, state-observed)
        out.append(return_point)
        time = t1
    if not out:
        raise ValueError("empty holdout")
    return out


if __name__ == "__main__":
    r,tau,c = identify_equally_spaced(20,26,29,20,4,2)
    h = Path(__file__).with_name("holdout.csv").read_text()
    print("R_K_per_W, tau_s, C_J_per_K:", r,tau,c)
    for row in replay(h,20,r,tau):
        print(row)
