"""Synthetic sign invariants; no motor or operating-system interfaces."""
from dataclasses import dataclass
from math import isfinite
@dataclass(frozen=True)
class Frame:
    phase_order: tuple[str,str,str]
    angle_sign: int
    torque_sign: int
def parity(order):
    if set(order)!={'a','b','c'} or len(order)!=3:
        raise ValueError('phase names must be a permutation')
    return (-1)**sum(order[i]>order[j] for i in range(3) for j in range(i+1,3))
def report(frame, omega, torque):
    if not isfinite(omega) or not isfinite(torque) or any(sign not in (-1,1) for sign in (frame.angle_sign,frame.torque_sign)):
        raise ValueError('invalid sign or scalar')
    mapped = frame.angle_sign*omega,frame.torque_sign*torque
    return {'phase_parity':parity(frame.phase_order),'mapped':mapped,
            'power':mapped[0]*mapped[1],'same_axis_sign':frame.angle_sign==frame.torque_sign}
if __name__=='__main__':
    print(report(Frame(('a','c','b'),-1,-1),2,.5))
