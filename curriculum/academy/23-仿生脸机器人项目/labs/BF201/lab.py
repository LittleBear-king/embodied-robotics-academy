"""人工合成的嘴唇事件。毫秒采用音频播放时钟。无需联网、相机或执行器。"""
from dataclasses import dataclass
import json
import statistics

@dataclass(frozen=True)
class Interval:
    start: int
    end: int
    label: str

def validate(items):
    last = -1
    for x in items:
        if x.start < 0 or x.start < last or x.end <= x.start:
            raise ValueError("invalid interval")
        last=x.end

def edges(series, close=.18, opening=.26):
    if not close < opening:
        raise ValueError('thresholds')
    prior=-1
    closed=False
    result=[]
    for t,aperture in series:
        if t <= prior or not 0 <= aperture <= 1:
            raise ValueError('bad measurement')
        prior=t
        if aperture<=close and not closed:
            result.append((t,'close')); closed=True
        elif aperture>=opening and closed:
            result.append((t,'open')); closed=False
    return result

def score(reference,observed,tolerance=90):
    # 同标签、保序、一一匹配。按最大匹配数、最小绝对总偏差打破歧义。
    from functools import lru_cache
    @lru_cache(None)
    def solve(i,j):
        if i==len(reference) or j==len(observed): return ()
        options=[solve(i+1,j),solve(i,j+1)]
        dt=observed[j][0]-reference[i][0]
        if observed[j][1]==reference[i][1] and abs(dt)<=tolerance:
            options.append(((i,j,dt),)+solve(i+1,j+1))
        return min(options,key=lambda a:(-len(a),sum(abs(x[2]) for x in a),a))
    a=solve(0,0); delta=[d for _,_,d in a]
    return dict(matches=len(a),miss=len(reference)-len(a),extra=len(observed)-len(a),
                signed_ms=delta,median_abs_ms=statistics.median(map(abs,delta)) if delta else None)

def run(delay=0):
    phon=[Interval(0,120,"m"),Interval(120,300,"a"),Interval(300,420,"m"),Interval(420,620,"a")]
    validate(phon)
    # 人工定义第一帧张嘴；以下视觉事件并非从发音标注复制。
    ref=[(40,"close"),(110,"open"),(280,"close"),(410,"open")]
    samples=[(t+delay,.1 if 40<=t<110 or 280<=t<410 else .6) for t in range(0,620,10)]
    return score(ref,edges(samples))
if __name__=="__main__":
    print(json.dumps({"fixture":"synthetic","nominal":run(),"late":run(40)},indent=2))
