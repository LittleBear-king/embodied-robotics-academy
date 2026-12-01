"""Synthetic description audit only. No actual instrument, wiring or measurement."""
from fractions import Fraction as F
from math import pi,sin,sqrt

NAME=('voltage_analog','line_pair','ac_true_rms','window_agree')
M={"name":NAME,"raw_unit":"toy_milli_v","factor":F(1,1000),"lo":F(0),"hi":F(10),
   "clip":"no","points":[2000,4000]}

def audit(r):
    if not all(x in r for x in M):
        return 'missing',None
    if r['name']!=NAME or r['raw_unit']!='toy_milli_v' or r['factor']!=F(1,1000):
        return 'wrong_measurand_or_scale',None
    if r['clip']!='no':
        return 'clipping_unknown_or_present',None
    v=[F(x)*r['factor'] for x in r['points']]
    if not v or min(v)<r['lo'] or max(v)>r['hi']:
        return 'range_hold',None
    return 'paper_data_only',v

def main():
    assert audit(M)==('paper_data_only',[F(2),F(4)])
    assert audit(dict(M,name=('voltage_analog','phase_neutral','ac_true_rms','window_agree')))[0]=='wrong_measurand_or_scale'
    assert audit(dict(M,name=('voltage_analog','line_pair','peak','window_agree')))[0]=='wrong_measurand_or_scale'
    assert audit(dict(M,points=[10001]))[0]=='range_hold'
    assert audit(dict(M,clip='unknown'))[0]=='clipping_unknown_or_present'
    assert audit({k:v for k,v in M.items() if k!='factor'})[0]=='missing'
    # Analytic versus direct time RMS for two equal-peak, different-waveform analogs.
    n=1024
    sine=[2*sin(2*pi*j/n) for j in range(n)]
    square=[2]* (n//2)+[-2]*(n//2)
    rms=lambda a:sqrt(sum(v*v for v in a)/len(a))
    assert abs(rms(sine)-sqrt(2))<1e-12 and rms(square)==2
    assert max(map(abs,sine))==max(map(abs,square))==2
    print('PASS: units and role, scaled range, clipping hold, equal peak but different RMS')
    print('No actual wiring, instrument choice, physical voltage, testing or approval.')

if __name__=='__main__':
    main()
