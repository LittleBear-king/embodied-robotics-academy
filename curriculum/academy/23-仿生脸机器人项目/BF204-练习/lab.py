"""Synthetic interval-based evidence about lower-lip/upper-incisor proximity, never force."""
import csv
from pathlib import Path
OUT=Path(__file__).with_name('output')
def classify(lo,hi,upper_teeth,lower_lip,pair,release):
    if lo>hi: raise ValueError('reversed interval')
    if not (upper_teeth and lower_lip and pair): return '不可判定'
    if hi<0: return '模型穿入待排错'
    if lo>1.0: return '间隙可辨'
    if lo<0 and hi>1.0: return '误差过大'
    if lo>=0 and hi<=1 and release: return '先接近后释放'
    if lo>=0 and hi<=1: return '近接证据'
    return '区间跨界'
def run():
    cases=[
      ('正常接近',.2,.7,1,1,1,0,'近接证据'),('完成释放',.2,.7,1,1,1,1,'先接近后释放'),
      ('二维重叠',.2,.7,1,1,0,0,'不可判定'),('上齿遮挡',.2,.7,0,1,1,0,'不可判定'),
      ('误差跨零',-.3,.7,1,1,1,0,'区间跨界'),('深穿模',-3,-1,1,1,1,0,'模型穿入待排错'),
      ('不确定度大',-.3,2,1,1,1,0,'误差过大'),('露齿但远离',2,3,1,1,1,0,'间隙可辨'),
      ('下唇遮挡',0,1,1,0,1,1,'不可判定'),('边界',0,1,1,1,1,0,'近接证据')]
    OUT.mkdir(exist_ok=True)
    with (OUT/'evidence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow('样本 下界毫米 上界毫米 上齿可见 下唇可见 深度配对 另证释放 输出'.split())
        for name,*args,want in cases:
            result=classify(*args)
            assert result==want, (name,result)
            w.writerow([name,*args,result])
    try: classify(2,1,1,1,1,0)
    except ValueError: pass
    else: raise AssertionError('reversed interval accepted')
    print('10 synthetic evidence cases and one invalid interval passed.')
if __name__=='__main__': run()
