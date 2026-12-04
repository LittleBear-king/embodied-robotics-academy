"""Fixed VAE-shaped arithmetic and independent paper feasibility gate; no training."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json, math
from pathlib import Path

CASES={
 'center_outside':((4,1),(3,1),(1,1),(0,0)),
 'inside_approx':((4,1),(3,1),(1,1),(-1,0)),
 'inside_half':((4,1),(3,1),(1,1),(-1,'1/2')),
 'other_noise':((4,1),(3,1),(1,1),(1,-1)),
 'prior_center':((0,0),(0,0),(1,1),(0,0)),
 'narrow_center':((4,1),(3,1),('1/2','1/2'),(0,0)),
 'same_observation_hidden':((4,1),(3,1),(1,1),(0,0)),
}

def card(name, values):
    obs,mu,sigma,e=map(lambda v:list(map(F,v)),values)
    z=[a+b*c for a,b,c in zip(mu,sigma,e)]
    a,b=z
    visible=[a+b,b]
    sse=sum((u-v)**2 for u,v in zip(visible,obs))
    unknown=name=='same_observation_hidden'
    # Separate interpretation contract: this case has no declared control mapping.
    status='unknown_mapping' if unknown else 'pass' if -2<=a<=2 and -3<=b<=3 else 'out_of_box'
    kl=.5*sum(float(m*m+s*s-1)-2*math.log(float(s)) for m,s in zip(mu,sigma))
    return dict(observation=list(map(str,obs)),mean=list(map(str,mu)),sigma=list(map(str,sigma)),
                epsilon=list(map(str,e)),latent=list(map(str,z)),decoded=list(map(str,visible)),
                sse=str(sse),kl_to_unit_prior=f'{kl:.9f}',constraint=status)
def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    dest=p.parse_args().new_dir
    d=dict(lesson='BF075',synthetic=True,trained=False,epsilon='fixed_probe_not_random_sample',
           cases={n:card(n,v) for n,v in CASES.items()})
    s=json.dumps(d,sort_keys=True,indent=2)+'\n'
    if dest:
        dest.mkdir()
        (dest/'report.json').write_text(s,encoding='utf-8')
    else:print(s,end='')
if __name__=='__main__':main()
