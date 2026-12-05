from argparse import ArgumentParser
from dataclasses import dataclass, replace
from hashlib import sha256
from json import dumps
from pathlib import Path

# Objects are made-up keys/bytes, never file locations. No archive extraction or networking.
@dataclass(frozen=True)
class Item:
    key: str
    edition: str
    visibility: str
    dependencies: tuple
    payload: bytes
    claimed_digest: str

def node(k,d=(),vis='paper-review',edition='v1'):
    content=(k+': synthetic\n').encode('ascii')
    return Item(k,edition,vis,d,content,sha256(content).hexdigest())

ITEMS=(node('claim',('protocol','result','limits')),node('protocol',('roster','runner')),
       node('result',('runner','roster','oracle')),node('limits'),node('roster'),
       node('runner'),node('oracle'),node('unused_private',vis='internal'))
WHITELIST=frozenset(('claim','protocol','result','limits','roster','runner','oracle'))

def change(name,**kw):
    return tuple(replace(i,**kw) if i.key==name else i for i in ITEMS)

def omit(name):
    return tuple(i for i in ITEMS if i.key!=name)

CASES=(
 ('clean',ITEMS,WHITELIST,True),
 ('reordered',ITEMS[::-1],WHITELIST,True),
 ('unlisted_required',ITEMS,WHITELIST-{'oracle'},True),
 ('missing_payload',omit('roster'),WHITELIST,True),
 ('digest_mismatch',change('roster',payload=b'new bytes\n'),WHITELIST,True),
 ('wrong_protocol',change('protocol',edition='v2'),WHITELIST,True),
 ('internal_dependency',change('oracle',visibility='internal'),WHITELIST,True),
 ('surprise_extra',ITEMS,WHITELIST|{'unused_private'},True),
 ('cycle',change('oracle',dependencies=('result',)),WHITELIST,True),
 ('duplicate_key',ITEMS+(ITEMS[0],),WHITELIST,True),
 ('not_replayed',ITEMS,WHITELIST,False),
)
def audit(case):
    name,items,included,replayed=case
    out={'id':name,'state':None,'reasons':[],'closure':None}
    index={x.key:x for x in items}
    if len(index)!=len(items):
        out.update(state='reject',reasons=['duplicate'])
        return out
    done=set(); active=set(); reached=set(); issues=set()
    def walk(key):
        if key in active:
            issues.add('cycle'); return
        if key in done: return
        reached.add(key)
        if key not in index:
            issues.add('missing_payload'); return
        x=index[key]
        active.add(key)
        if x.edition!='v1': issues.add('wrong_edition')
        if x.visibility!='paper-review': issues.add('visibility')
        if sha256(x.payload).hexdigest()!=x.claimed_digest: issues.add('digest')
        for d in x.dependencies: walk(d)
        active.remove(key)
        done.add(key)
    walk('claim')
    if reached-included or reached-WHITELIST:
        issues.add('closure_not_listed')
    if included-reached: issues.add('unexpected_included')
    if included-WHITELIST: issues.add('outside_allowlist')
    if issues:
        out.update(state='reject',reasons=sorted(issues))
    else:
        out.update(state='mock_ready' if replayed else 'replay_pending',
                   reasons=[] if replayed else ['needs_fresh_replay'],closure=sorted(reached))
    return out

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    out={'cases':[audit(c) for c in CASES], 'actual_release':False}
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf-8')
