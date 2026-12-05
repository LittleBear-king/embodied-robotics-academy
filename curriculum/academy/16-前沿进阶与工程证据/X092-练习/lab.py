from argparse import ArgumentParser
from json import dumps
from pathlib import Path

ORDER={'N':0,'?':1,'Y':2}
BRANCHES={
 'open_code':('YY',), 'limited_weights':('YN',), 'unresolved_data':('??',),
 'toy_alternative':('YN','NY'), 'complete_option':('YN','YY'),
 'no_use':('NN',), 'asset_scope_unknown':('Y?',),
}
CASES=(
    ('ready_anchor','v1','equal',('open_code','complete_option'),3),
    ('higher_local_only','v1','equal',('open_code','limited_weights'),4),
    ('missing_permission','v1','equal',('open_code','unresolved_data'),4),
    ('mix_two_branches','v1','equal',('toy_alternative',),4),
    ('wrong_interface','v1','extra-input',('open_code',),4),
    ('wrong_metric','v2','equal',('open_code',),4),
    ('not_replayable','v1','equal',('open_code',),None),
    ('mixed_issue','v1','extra-input',('no_use',),4),
    ('missing_dependency_key','v1','equal',('open_code','not_in_inventory'),4),
    ('available_fallback','v1','equal',('open_code',),2),
    ('local_known_share_unknown','v1','equal',('asset_scope_unknown',),4),
)

def permission_strength(groups, wanted):
    return min(max(min(ORDER[branch[i]] for i in wanted) for branch in group) for group in groups)

def get_permissions(parts, wanted):
    if not parts or any(k not in BRANCHES for k in parts):
        return None
    return permission_strength((BRANCHES[i] for i in parts), wanted)

def assess(c):
    name, rule, interface, parts, paper_count=c
    local=get_permissions(parts,(0,))
    package=get_permissions(parts,(0,1))
    tech='incomparable' if rule!='v1' or interface!='equal' else 'not_replayed' if paper_count is None else 'matched'
    return {'id':name,'technical':tech,'local': None if local is None else ('N','?','Y')[local],
            'package':None if package is None else ('N','?','Y')[package],
            'qualifies':package==2 and tech=='matched','input_card_teaching_count':paper_count}

def choose(results):
    elig=[c for c in results if c['qualifies']]
    chosen=min(elig,key=lambda c:(-c['input_card_teaching_count'],c['id']),default=None)
    return {'cards':results,'selected':chosen['id'] if chosen else None,
            'eligible':sorted(c['id'] for c in elig)}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    out=choose([assess(c) for c in CASES])
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf-8')
