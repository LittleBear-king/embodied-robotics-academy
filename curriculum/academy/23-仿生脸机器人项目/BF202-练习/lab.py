"""Offline counterexample; timing fixtures are invented, not normative speech data."""
import csv, hashlib, io, json, wave, struct, math, random, sys
from pathlib import Path

def lip(t):
    return min(3500, max(200, (40-t)*165+200, (t-100)*165+200)) # micrometres

def frames(phase=0, step=10, drop=()):
    return [(t,None if t in drop else lip(t)) for t in range(phase,201,step)]

def brackets(f, threshold=500):
    closed=[t for t,g in f if g is not None and g<=threshold]
    if not closed:return None,None
    prev=[t for t,g in f if t<closed[0] and g is not None and g>threshold]
    after=[t for t,g in f if t>closed[-1] and g is not None and g>threshold]
    return (prev[-1] if prev else None,closed[0]),(closed[-1],after[0] if after else None)

def signal(name):
    randomizer=random.Random(9)
    raw=[]
    for i in range(3840):
        t=i/16
        if name=='ma':
            amp=0 if t<40 else (4500 if t<104 else 9000)
            v=amp*math.sin(2*math.pi*125*i/16000)
        else:
            start=116 if name=='ba' else 174
            v=24000 if i==1664 else (randomizer.randint(-1400,1400) if 104<t<start else
                9000*math.sin(2*math.pi*125*(i-16*start)/16000) if t>=start else 0)
        raw.append(round(v))
    return raw

def render(out):
    out.mkdir(parents=True,exist_ok=True)
    outrows=[]
    for name in ('ba','pa','ma'):
        data=signal(name)
        with wave.open(str(out/(name+'.wav')),'wb') as w:
            w.setparams((1,2,16000,0,'NONE','not compressed'))
            w.writeframes(struct.pack('<'+'h'*len(data),*data))
        buf=io.StringIO(newline=''); writer=csv.writer(buf);writer.writerow(('t_ms','gap_um'));writer.writerows(frames())
        b=buf.getvalue().encode();(out/(name+'.csv')).write_bytes(b)
        # Oracle event annotations, not an automatic detector.
        burst, voice={'ba':(104,116),'pa':(104,174),'ma':(None,40)}[name]
        outrows.append(dict(case=name,visual_sha256=hashlib.sha256(b).hexdigest(),
                       closure=brackets(frames()),burst_ms=burst,voice_ms=voice,
                       vot_ms=None if burst is None else voice-burst))
    return dict(cases=outrows,late_phase=brackets(frames(5,20)),occluded=brackets(frames(drop=(100,110))),
                release_right_censored=brackets(frames()[:11]))

def test(out):
    result=render(out); a,b,c=result['cases']
    assert a['visual_sha256']==b['visual_sha256']==c['visual_sha256']
    assert [r['vot_ms'] for r in result['cases']]==[12,70,None]
    assert brackets(frames())==((30,40),(100,110))
    assert result['late_phase']==((25,45),(85,105))
    assert result['occluded']==((30,40),(90,120))
    assert result['release_right_censored']==((30,40),(100,None))
    assert brackets([(0,None),(10,None)])==(None,None)
    for name in ('ba','pa','ma'):
        with wave.open(str(out/(name+'.wav')),'rb') as w:
            assert (w.getframerate(),w.getnframes())==(16000,3840)
            raw=struct.unpack('<3840h',w.readframes(3840))
            if name!='ma':
                assert raw[1664]==24000
                k=16*({'ba':116,'pa':174}[name])
                assert raw[k:k+128]==raw[k+128:k+256]
            else:assert raw[768:896]==raw[896:1024]
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    print(json.dumps(test(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'output'),indent=2))
