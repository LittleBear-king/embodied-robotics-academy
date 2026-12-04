from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import json

def review(*, branch='hold', spans=((0,2,'retained'),(2,4,'retained')),
           incident='P14', era=2, old_request=False, returning=True, tail='retained'):
    session=('old_request_review' if old_request else
             'isolated_for_review' if returning else 'no_return_review')
    expected={'hold':('retained','retained'),
              'unload':('transferred','empty'),
              'manual':('supported','supported')}[branch]
    if (incident,era)!=('P14',2):
        result='foreign_evidence'
    else:
        cursor=0
        claims=set()
        result=None
        for start,end,state in spans:
            if not 0<=start<end<=4 or start<cursor:
                result='interval_conflict'
                break
            if cursor<start:
                result='coverage_gap'
                break
            cursor=end
            claims.add(state)
        if result is None:
            if cursor!=4:
                result='coverage_gap'
            elif 'unknown' in claims or tail=='unknown':
                result='unknown_witness'
            elif claims!={expected[0]} or tail!=expected[1]:
                result='different_outcome'
            else:
                result='paper_consequence_only'
    return dict(record=result,return_review=session,real_motion_authority='none')

cards={
    'hold':{},'unload':{'branch':'unload','spans':((0,4,'transferred'),),'tail':'empty'},
    'manual':{'branch':'manual','spans':((0,4,'supported'),),'tail':'supported'},
    'inner_gap':{'spans':((0,1,'retained'),(2,4,'retained'))},
    'end_gap':{'spans':((0,3,'retained'),)},
    'overlap':{'spans':((0,3,'retained'),(2,4,'retained'))},
    'foreign_era':{'era':1},'foreign_incident':{'incident':'P13'},
    'unknown_span':{'spans':((0,4,'unknown'),)},'unknown_tail':{'tail':'unknown'},
    'different_tail':{'tail':'empty'},'different_span':{'spans':((0,4,'supported'),)},
    'old_request':{'old_request':True},'no_return':{'returning':False},
}
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    path=p.parse_args().new_dir
    path.mkdir()
    report={'scope':'synthetic-records-only','cards':{k:review(**v) for k,v in cards.items()},
            'grid':{'|'.join((b,a,z,str(old),str(ret))):review(branch=b,spans=((0,4,a),),
                         tail=z,old_request=old,returning=ret)
                         for b,a,z,old,ret in product(('hold','unload','manual'),
                         ('retained','transferred','supported','unknown'),
                         ('retained','empty','supported','unknown'),(False,True),(False,True))}}
    (path/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
