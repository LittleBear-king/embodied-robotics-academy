"""Independent fixed points and analytic KL checks."""
import json,math,sys
from pathlib import Path
EX={
 'center_outside':(['0','0'],['3','1'],['4','1'],'0','out_of_box'),
 'inside_approx':(['-1','0'],['2','1'],['3','1'],'1','pass'),
 'inside_half':(['-1','1/2'],['2','3/2'],['7/2','3/2'],'1/2','pass'),
 'other_noise':(['1','-1'],['4','0'],['4','0'],'1','out_of_box'),
 'prior_center':(['0','0'],['0','0'],['0','0'],'0','pass'),
 'narrow_center':(['0','0'],['3','1'],['4','1'],'0','out_of_box'),
 'same_observation_hidden':(['0','0'],['3','1'],['4','1'],'0','unknown_mapping'),
}
def req(ok,why):
    if not ok: raise SystemExit(why)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req((d['lesson'],d['synthetic'],d['trained'],d['epsilon'])==
        ('BF075',True,False,'fixed_probe_not_random_sample'),'meta')
    req(d['cases'].keys()==EX.keys(),'case coverage')
    for n,(e,z,vis,sse,status) in EX.items():
        r=d['cases'][n]
        req((r['epsilon'],r['latent'],r['decoded'],r['sse'],r['constraint'])==(e,z,vis,sse,status),n)
        req(r['sigma']==(['1/2','1/2'] if n=='narrow_center' else ['1','1']),n+' scale')
        req(r['observation']==(['0','0'] if n=='prior_center' else ['4','1']),n+' input')
        req(r['mean']==(['0','0'] if n=='prior_center' else ['3','1']),n+' mean')
        k=(17/4+math.log(4)) if n=='narrow_center' else 0 if n=='prior_center' else 5
        req(abs(float(r['kl_to_unit_prior'])-k)<1e-8,n+' analytic KL')
    print('BF075: 7 exact decode cases, independent KL and separate feasibility checks passed')
if __name__=='__main__':main()
