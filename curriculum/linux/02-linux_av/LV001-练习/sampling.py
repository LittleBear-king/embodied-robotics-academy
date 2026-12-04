"""Offline teaching experiment. No external modules, sound devices or wall clocks."""
import argparse
import csv
import json
import math
from pathlib import Path
import struct
import wave

TAU = 2*math.pi

def tone(r, f, n, phase=0):
    return math.cos(TAU * (f*n % r)/r + phase)

def env(n, r):
    return min(1, n/(r/100), (r//10-1-n)/(r/100))

def samples(r, f):
    return [0.6*env(i,r)*tone(r,f,i) for i in range(r//10)]

def rms(xs):
    return math.sqrt(sum(x*x for x in xs)/len(xs))

def amp(xs, f, r):
    return 2*math.hypot(sum(v*tone(r,f,i) for i,v in enumerate(xs)),
                        sum(v*tone(r,f,i,-math.pi/2) for i,v in enumerate(xs)))/len(xs)

def fold(r,f):
    return abs((f+r/2)%r-r/2)

def sinc(x):
    return math.sin(math.pi*x)/(math.pi*x) if x else 1.

def kernel(m=32, cutoff=3500/16000):
    h=[2*cutoff*sinc(2*cutoff*j)*(.54+.46*math.cos(math.pi*j/m))
       for j in range(-m,m+1)]
    return [v/sum(h) for v in h]

def savewav(path,r,x):
    vals=[round(32767*v) for v in x]
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,r,len(x),'NONE','not compressed'))
        w.writeframes(struct.pack('<%dh'%len(x),*vals))
    with wave.open(str(path),'rb') as w:
        assert w.getparams()[:4]==(1,2,r,len(x))
        vals=struct.unpack('<%dh'%len(x),w.readframes(len(x)))
    return max(abs(v/32767-y) for v,y in zip(vals,x))

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    result={}
    for r in (4000,8000,16000):
        group={}
        for f in (1000,3000,5000,11000):
            x=samples(r,f); a=fold(r,f)
            error=savewav(out/f'f{f}_r{r}.wav',r,x)
            # central steady 40 ms, integer cycles, normalized amplitude
            group[f]={'apparent_hz':a,'amplitude':amp(x[r//50:3*r//50],a,r),
                      'quant_err_max':error,'frames':len(x)}
            assert abs(group[f]['amplitude']-.6)<1e-10
            assert error<=.5/32767+1e-12
        pair=rms([x-y for x,y in zip(samples(r,3000),samples(r,5000))])
        assert (pair<1e-10) if r<16000 else (pair>.4)
        group['pair_rms']=pair
        result[r]=group
    # tone src extends on either side of interval, no artificial padding
    r=16000; h=kernel(); m=len(h)//2
    src=lambda i:.6*tone(r,1000,i)+.3*tone(r,5000,i)
    raw=[src(2*i) for i in range(800)]
    clean=[sum(v*src(2*i+j-m) for j,v in enumerate(h)) for i in range(800)]
    result['decimation']={'raw_3k':amp(raw,3000,8000),
                          'fir_3k':amp(clean,3000,8000),
                          'fir_1k':amp(clean,1000,8000),'delay_samples_if_causal':m}
    assert result['decimation']['fir_3k']<.003
    assert abs(result['decimation']['fir_1k']-.6)<.01
    rows=[]
    for i, delay in enumerate((1,8,2,5,1,6)):
        rows.append((i,80*i,10*i,10*i+10+delay))
    with (out/'blocks.csv').open('w', newline='') as f:
        w=csv.writer(f); w.writerow(('block','first_frame','capture_first_ms','host_receipt_ms'));w.writerows(rows)
    assert all(b[1]-a[1]==80 for a,b in zip(rows,rows[1:]))
    assert len(set(b[3]-a[3] for a,b in zip(rows,rows[1:])))>1
    result['timing']={'capture_period_ms':10,'receipt_intervals_ms':[b[3]-a[3] for a,b in zip(rows,rows[1:])]}
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    print('OK: 12 PCM files, alias witnesses, decimation control, clock trace')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path)
    main(p.parse_args().out)
