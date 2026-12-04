from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json

concepts={
    'K1':{'A':5,'B':4},
    'K2':{'A':3,'B':5},
    'K3':{'A':2,'B':2},
    'K4':{'A':7,'B':6},
}

def stamp(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def paper(order, offset=2, label=2, visible=False, scores=None):
    src=concepts if scores is None else scores
    seen=[]; mapping={}
    for i,(case,pair) in enumerate(src.items()):
        first=order[i]
        methods=(first,'B' if first=='A' else 'A')
        for j,m in enumerate(methods):
            code=f'{case}-{j+1}'
            # The fictional label effect is deliberately controlled; no real ratings.
            fav=label if visible and m=='A' else 0
            seen.append({'code':code,'case':case,'slot':j+1,'score':pair[m]+(offset if j==0 else 0)+fav})
            mapping[code]=m
    return seen,mapping

def inspect(rows,lock,mapping):
    if stamp(rows)!=lock:
        return {'status':'ledger_changed'}
    if any(set(r)!={'code','case','slot','score'} for r in rows):
        return {'status':'extra_field'}
    ids=[r['code'] for r in rows]
    if len(set(ids))!=len(ids) or set(ids)!=set(mapping):
        return {'status':'bad_mapping'}
    cells={}
    for r in rows:
        k=r['case']; m=mapping[r['code']]; s=r['slot']
        if k not in concepts or m not in ('A','B') or s not in (1,2):
            return {'status':'bad_mapping'}
        cell=cells.setdefault(k,{})
        if m in cell:
            return {'status':'bad_mapping'}
        cell[m]=(r['score'],s)
    if set(cells)!=set(concepts) or any(set(v)!={'A','B'} or v['A'][1]==v['B'][1] for v in cells.values()):
        return {'status':'bad_mapping'}
    diff={k:v['A'][0]-v['B'][0] for k,v in cells.items()}
    first_A=sum(v['A'][1]==1 for v in cells.values())
    return {'status':'synthetic_contrast','paired_differences':diff,
            'A_first':first_A,'B_first':4-first_A,'mean':str(F(sum(diff.values()),4))}

def result(order,offset=2,label=2,visible=False):
    rows,key=paper(order,offset,label,visible)
    return inspect(rows,stamp(rows),key)

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    rows,key=paper('ABBA')
    altered=[{**rows[0],'score':90},*rows[1:]]
    leaked=[{**rows[0],'method':'A'},*rows[1:]]
    bad_key={**key,rows[0]['code']:key[rows[1]['code']]}
    cases={'balanced_blind':result('ABBA'),'swapped_balanced':result('BAAB'),
           'all_A_first':result('AAAA'),'all_B_first':result('BBBB'),
           'balanced_named_bias':result('ABBA',visible=True),'no_position_bias':result('AAAA',offset=0),
           'changed_after_lock':inspect(altered,stamp(rows),key),
           'revealing_field':inspect(leaked,stamp(leaked),key),
           'bad_map':inspect(rows,stamp(rows),bad_key)}
    grid={f'{o}|{shift}|{bias}':result(o,shift,bias,visible=True)
          for o,shift,bias in product(('ABBA','BAAB','AAAA','BBBB'),(-2,0,2),(0,2))}
    report={'scope':'synthetic-blinding-only','cases':cases,'grid':grid,
            'locked_example':{'rows':rows,'digest':stamp(rows),'reveal':key}}
    (d/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
