"""理想 CFR 的有理时间轴与整数时基，无视频和设备访问。"""
from fractions import Fraction as F
import csv,sys
RATES={'24000/1001':F(24000,1001),'30000/1001':F(30000,1001),
       '60000/1001':F(60000,1001),'30':F(30)}
TICK=90000
def elapsed(intervals,rate):
    if intervals<0 or rate<=0: raise ValueError('invalid CFR')
    return F(intervals,1)/rate
def nearest(x):
    if x<0:raise ValueError('nonnegative only')
    return (2*x.numerator+x.denominator)//(2*x.denominator)
def cumulative_pts(index,rate,clock=TICK):
    if clock<=0: raise ValueError('clock')
    return nearest(elapsed(index,rate)*clock)
def bad_step_pts(index,rate,clock=TICK):
    return index*cumulative_pts(1,rate,clock)
def table():
    yield ('rate[frames/s]','index[frame]','period_count',
           'exact_elapsed[s,fraction]','time_base[s/tick]','pts[tick]',
           'naive_fixed_step[tick]','fixed_minus_cumulative[tick]')
    for label,rate in RATES.items():
        for n in (0,1,2,3,4,1000,108000):
            p=cumulative_pts(n,rate)
            b=bad_step_pts(n,rate)
            yield (label,n,n,elapsed(n,rate),'1/90000',p,b,b-p)
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
