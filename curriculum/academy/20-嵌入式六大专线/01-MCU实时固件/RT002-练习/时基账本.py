"""虚构设备、边界对齐模型；不读取系统或设备时钟。"""
from fractions import Fraction as F
import json

def ledger(source_hz, upstream, psc, arr):
    if not all(type(n) is int for n in (source_hz, upstream, psc, arr)):
        raise TypeError("只接受整数时钟参数")
    if min(source_hz, upstream) < 1 or min(psc, arr) < 0:
        raise ValueError("频率与分频必须为正，寄存器非负")
    tick = F(upstream*(psc+1), source_hz)
    return tick, tick*(arr+1)

def pattern(clock, target, cycles):
    ratio = F(clock, target)
    if ratio < 1 or cycles < 0:
        raise ValueError("模型要求每个周期至少一个计数")
    edges = [i*ratio.numerator//ratio.denominator for i in range(cycles+1)]
    return [b-a for a,b in zip(edges,edges[1:])]

def bounds(n, tick, ppm):
    if not (0 <= ppm < 1000000) or n < 0 or tick <= 0: raise ValueError
    e = F(ppm, 1000000)
    return n*tick/(1+e), n*tick/(1-e)

def ceil(v): return -(-v.numerator//v.denominator)

def report():
    tick, cycle = ledger(24000000,2,7,1499)
    p = pattern(32768,1000,1000)
    return dict(tick_s=str(tick),cycle_s=str(cycle),short=p.count(32),
                long=p.count(33),sum_ticks=sum(p),worst_early_ticks=str(max(
                F(k*32768,1000)-sum(p[:k]) for k in range(1001))),
                wall_bounds_s=list(map(str,bounds(1500,tick,50))))
if __name__ == '__main__': print(json.dumps(report(),indent=2))
