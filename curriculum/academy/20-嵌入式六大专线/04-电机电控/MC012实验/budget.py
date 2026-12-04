"""Offline interval budgeting for internally generated voltage examples."""
from fractions import Fraction as F

def budget(span, zero, contributors, gain_times_r):
    low, high=map(F,span)
    mid=F(zero)
    scale=F(gain_times_r)
    if not low<mid<high or scale<=0:
        raise ValueError("invalid window or conversion")
    terms=[tuple(map(F,item)) for item in contributors]
    if any(a>b for a,b in terms): raise ValueError("reversed contribution")
    a=sum((lo for lo,_ in terms),F(0))
    b=sum((hi for _,hi in terms),F(0))
    size=max(abs(a),abs(b))
    return {'offset_fraction':(mid-low)/(high-low),
            'error_fraction':size/(high-low),
            'error_current':(a/scale,b/scale),
            'headroom':(mid+a-low,high-mid-b)}
if __name__=='__main__':
    print(budget((0,3),1,[('-0.02','0.02'),('-0.01','0.03')],'.2'))
