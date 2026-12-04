"""Fabricated q-current estimator; this module has no hardware inputs."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Slope:
    kt: float
    current_convention: str
    max_abs_amp: float
    provenance: str

def estimate(iq, convention, slope, gear=1, eta=1, orientation=1):
    from math import isfinite
    if not all(map(isfinite, (iq,slope.kt,slope.max_abs_amp,gear,eta))):
        raise ValueError("nonfinite input")
    if slope.kt<=0 or slope.max_abs_amp<=0 or gear<=0 or not 0<eta<=1 or orientation not in {-1,1}:
        raise ValueError("bad model")
    if not slope.provenance or convention!=slope.current_convention:
        return None
    if abs(iq)>slope.max_abs_amp: return None
    shaft=iq*slope.kt
    return shaft,shaft*gear*eta*orientation

if __name__=='__main__':
    print(estimate(2,'phase-peak',Slope(0.08,'phase-peak',3,'synthetic-A'),5,.75,-1))
