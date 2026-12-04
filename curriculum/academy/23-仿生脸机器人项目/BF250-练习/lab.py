"""BF250: sealed fictional release dossiers; no deployment or external inputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

BASE = {'artifact':'B0', 'fixture':'F1', 'policy':'P1',
        'loss':{'common':12,'occlusion':18,'switch':15}}
WEIGHTS={'common':8,'occlusion':1,'switch':1}
POLICY={'id':'P1','min_gain':10,'max_slice_regression':1,'protected':'occlusion',
        'max_msec':60,'max_mem':12,'max_compute_total':80}
BASE_COMPUTE={'session':'review-synthetic','duration':{'measure':8,'failed':0},
              'latency':30,'memory':5}
CASES={
    'eligible':({'common':9,'occlusion':18,'switch':14},(35,8,30,20),('reviewed',)),
    'protected_regression':({'common':8,'occlusion':22,'switch':12},(35,8,30,20),('reviewed',)),
    'weak_gain':({'common':11,'occlusion':18,'switch':15},(35,8,30,20),('reviewed',)),
    'runtime_budget':({'common':9,'occlusion':18,'switch':14},(61,8,30,20),('reviewed',)),
    'resource_stack':({'common':9,'occlusion':18,'switch':14},(35,13,45,36),('reviewed',)),
    'negative_missing':({'common':9,'occlusion':18,'switch':14},(35,8,30,20),()),
    'slice_missing':({'common':9,'switch':14},(35,8,30,20),('reviewed',)),
    'fixture_mismatch':({'common':9,'occlusion':18,'switch':14},(35,8,30,20),('reviewed',)),
    'tie':({'common':12,'occlusion':18,'switch':15},(35,8,30,20),('reviewed',)),
}


def complete_nonnegative(d, keys):
    return set(d)==set(keys) and all(type(v) is int and v>=0 for v in d.values())


def judge(candidate,ledger,neg):
    if candidate['fixture']!=BASE['fixture'] or candidate['policy']!=BASE['policy']:
        return None, ['incomparable']
    if not complete_nonnegative(candidate['loss'],WEIGHTS):
        return None, ['incomplete_slices']
    if not complete_nonnegative(ledger,('latency','memory','measure','failed')) or not neg:
        return None, ['incomplete_evidence']
    delta={s:BASE['loss'][s]-candidate['loss'][s] for s in WEIGHTS}
    gain=sum(WEIGHTS[s]*d for s,d in delta.items())
    reasons=[]
    if gain<POLICY['min_gain']:reasons.append('insufficient_gain')
    if delta[POLICY['protected']] < -POLICY['max_slice_regression']: reasons.append('protected_regression')
    if ledger['latency']>POLICY['max_msec']:reasons.append('latency_over')
    if ledger['memory']>POLICY['max_mem']:reasons.append('memory_over')
    if ledger['measure']+ledger['failed']>POLICY['max_compute_total']:reasons.append('compute_total_over')
    return gain,reasons


def blob(d):
    return (json.dumps(d,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def run():
    settings={'fixtures':{'id':'F1','frozen_slice_weights':WEIGHTS},'policy':POLICY,
              'baseline':BASE,'baseline_compute':BASE_COMPUTE,'cases':{}}
    table=[]
    for name,(loss,resources,negative) in CASES.items():
        ledger=dict(zip(('latency','memory','measure','failed'),resources))
        candidate={'artifact':'C-'+name,'fixture':'F2' if name=='fixture_mismatch' else 'F1',
                   'policy':'P1','loss':loss}
        neg=[{'status':v,'record':'synthetic prior recipe rejected; not a real training result'}
             for v in negative]
        item={'candidate':candidate,'ledger':ledger,'negative_results':neg}
        settings['cases'][name]=item
        gain,reasons=judge(candidate,ledger,neg)
        table.append((name,'' if gain is None else gain,';'.join(reasons),
                      'retain_baseline' if reasons else 'eligible_for_review',
                      digest(blob(item))))
    expected=['','protected_regression','insufficient_gain','latency_over',
              'memory_over;compute_total_over','incomplete_evidence','incomplete_slices',
              'incomparable','insufficient_gain']
    if [r[2] for r in table]!=expected or table[0][1]!=25 or table[1][1]!=31:
        raise RuntimeError('policy regression')
    b=blob(settings)
    if digest(b)==digest(b+b' '):
        raise RuntimeError('tamper counterexample failed')
    return b,table


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--new-dir',type=Path)
    args=p.parse_args()
    dossier,rows=run()
    if args.new_dir:
        args.new_dir.mkdir()
        with (args.new_dir/'dossier.json').open('xb') as f:f.write(dossier)
        with (args.new_dir/'dossier.sha256').open('x',encoding='ascii',newline='') as f:
            f.write(digest(dossier)+'  dossier.json\n')
        with (args.new_dir/'decisions.csv').open('x',encoding='utf-8',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(('case','weighted_gain','reasons','status','case_sha256'))
            writer.writerows(rows)
    print('BF250: 9 fictional proposals, 1 eligible for review, 8 retain baseline; no release')
