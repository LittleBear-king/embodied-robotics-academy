"""只生成归一化、无设备的合成波形与量化账本。"""
import math

def encode(value,bits):
    if bits<2 or not math.isfinite(value):raise ValueError('invalid input')
    scale=1<<(bits-1)
    nearest=math.floor(value*scale+0.5)
    bounded=max(-scale,min(scale-1,nearest))
    return bounded,bounded/scale,bounded!=nearest

def sine(length,cycles,peak):
    return [peak*math.sin(math.tau*cycles*i/length) for i in range(length)]

def report(samples,bits):
    rows=[(i,v,*encode(v,bits)) for i,v in enumerate(samples)]
    if not rows:raise ValueError('empty samples')
    square=lambda seq: sum(v*v for v in seq)/len(rows)
    signal=square([r[1] for r in rows])
    error=square([r[3]-r[1] for r in rows])
    return {'rows':rows,'signal_rms':math.sqrt(signal),'error_rms':math.sqrt(error),
            'overloads':sum(r[4] for r in rows),
            'sqnr_db':10*math.log10(signal/error) if signal>0 and error>0 else None}

def cases():
    return {name:report(sine(512,13,peak),bits) for name,peak,bits in
            [('quiet8',0.03,8),('normal8',0.75,8),('normal12',0.75,12),('over8',1.25,8)]}

if __name__=='__main__':
    for name,v in cases().items():
        print(name, {k:v[k] for k in v if k!='rows'})
        print('index/input[FS]/code[count]/output[FS]/bounded',v['rows'][:6])
