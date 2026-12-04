"""BF252: fictional permissions and artifact IDs; no media, persons, or external I/O."""
import argparse
import csv
from pathlib import Path

# owner, modality, purpose, boundary, start (inclusive), stop (exclusive), revoke day
GRANTS={
 'G-V':('A','sound','review','local',1,9,6),
 'G-S':('A','shape','review','local',1,9,None),
 'G-B':('B','shape','review','local',2,5,None),
}
# Synthetic metadata only. Each artifact lists its direct inputs.
ASSETS={
 'voice':('G-V',()), 'shape':('G-S',()), 'other_shape':('G-B',()),
 'cut':(None,('voice',)), 'combo':(None,('cut','shape')),
 'unknown':(None,()), 'broken':(None,('ghost',)), 'loop':(None,('loop',)),
}
REQUESTS=(
 ('voice_ok','voice',4,'review','local'),
 ('shape_after_voice_revoke','shape',7,'review','local'),
 ('joined_before','combo',5,'review','local'),
 ('joined_revoked','combo',6,'review','local'),
 ('cut_revoked','cut',7,'review','local'),
 ('purpose_changed','voice',4,'train','local'),
 ('audience_changed','shape',4,'review','external'),
 ('expired_exact','other_shape',5,'review','local'),
 ('before_start','other_shape',1,'review','local'),
 ('unknown_origin','unknown',4,'review','local'),
 ('broken_origin','broken',4,'review','local'),
 ('cycle_origin','loop',4,'review','local'),
)


def lineage(asset, path=()):
    if asset not in ASSETS or asset in path:
        return set(),False
    grant,parents=ASSETS[asset]
    if grant in GRANTS and not parents:
        return {grant},True
    if grant is not None or not parents:
        return set(),False
    ids=set()
    for parent in parents:
        found,ok=lineage(parent,path+(asset,))
        if not ok:return set(),False
        ids.update(found)
    return ids,True


def check(asset,day,purpose,boundary):
    ids,ok=lineage(asset)
    if not ok:return '', 'unknown_lineage'
    flags=set()
    for g in ids:
        _,_,allowed,where,start,stop,revoke=GRANTS[g]
        if revoke is not None and day>=revoke:flags.add('revoked')
        if not start<=day<stop:flags.add('outside_term')
        if allowed!=purpose:flags.add('purpose_denied')
        if where!=boundary:flags.add('boundary_denied')
    return ';'.join(sorted(ids)),';'.join(sorted(flags))


def run():
    results=[]
    for name,asset,day,purpose,boundary in REQUESTS:
        ids,reason=check(asset,day,purpose,boundary)
        results.append((name,asset,day,purpose,boundary,ids,reason,'hold' if reason else 'scope_ok'))
    reasons=['','','','revoked','revoked','purpose_denied','boundary_denied',
             'outside_term','outside_term','unknown_lineage','unknown_lineage','unknown_lineage']
    if [r[-2] for r in results]!=reasons:raise RuntimeError('permission fixture mismatch')
    # Inventory only: list eligible lineage for fictional revocation; never deletes.
    inventory=[]
    for a in ASSETS:
        ids,ok=lineage(a)
        status='needs_review' if not ok else 'block_and_reconcile' if 'G-V' in ids else 'not_in_lineage'
        inventory.append((a,';'.join(sorted(ids)),status))
    if [a for a,_,s in inventory if s=='block_and_reconcile']!=['voice','cut','combo']:
        raise RuntimeError('revocation impact mismatch')
    return {
      'grants.csv': ('grant,fictional_owner,modality,purpose,boundary,start,stop,revoke',
                     [(g,*v) for g,v in GRANTS.items()]),
      'assets.csv': ('asset,grant,parents',[(a,g,';'.join(p)) for a,(g,p) in ASSETS.items()]),
      'decisions.csv': ('case,asset,day,purpose,boundary,grants,reason,status',results),
      'revocation-inventory.csv': ('asset,grants,inventory_status',inventory),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--new-dir',type=Path)
    a=p.parse_args()
    report=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for n,(h,rows) in report.items():
            with (a.new_dir/n).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n'); w.writerow(h.split(','));w.writerows(rows)
    print('BF252: 12 fictional uses; inventory only; no media or deletion')
