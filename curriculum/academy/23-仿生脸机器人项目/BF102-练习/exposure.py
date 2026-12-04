"""Synthetic single-clock timestamps and angular motion; no camera or robot IO."""
import argparse, csv, math
from pathlib import Path

def wrap(x):
    return (x + 180) % 360 - 180

def scene(t):
    return wrap(170 + 65*t + 8*math.sin(2*t))

def generate(count=48):
    rows=[]
    for i in range(count):
        cap=1_000_000_000+i*40_000_000
        arrive=cap+(14+(i*7)%13)*1_000_000
        done=arrive+(120 if i%11==0 else 19+i%5)*1_000_000
        theta=scene((cap-1_000_000_000)/1e9)
        rows.append(dict(seq=i,capture_ns=cap,arrival_ns=arrive,completion_ns=done,
                         bearing_deg=theta))
    return rows

def metrics(r):
    c,a,d=[r[k] for k in ('capture_ns','arrival_ns','completion_ns')]
    if not c<=a<=d: raise ValueError('invalid causal order in a shared clock')
    origin=1_000_000_000
    return dict(transport_ms=(a-c)/1e6,processing_ms=(d-a)/1e6,age_ms=(d-c)/1e6,
        arrival_error_deg=wrap(r['bearing_deg']-scene((a-origin)/1e9)),
        completion_error_deg=wrap(r['bearing_deg']-scene((d-origin)/1e9)))

def accept(rows,max_age_ms=90):
    latest=-1
    for r in sorted(rows,key=lambda x:(x['completion_ns'],x['seq'])):
        if metrics(r)['age_ms']>max_age_ms: why='expired'
        elif r['capture_ns']<=latest: why='not_newer'
        else:
            why='accepted'
            latest=r['capture_ns']
        yield r['seq'],why

def run(out):
    rows=generate()
    decision=dict(accept(rows))
    rec=[dict(**r,**metrics(r),decision=decision[r['seq']]) for r in rows]
    with Path(out).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rec[0]));w.writeheader();w.writerows(rec)
    print(f"frames={len(rows)} accepted={sum(v=='accepted' for v in decision.values())} max_arrival_error={max(abs(x['arrival_error_deg']) for x in rec):.3f}deg")
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');run(p.parse_args().output)
