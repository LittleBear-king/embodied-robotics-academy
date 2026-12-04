from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent offline audit mismatch')

def record(r,s='isolated_for_review'):
    return {'record':r,'return_review':s,'real_motion_authority':'none'}

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','grid'} and o['scope']=='synthetic-records-only')
expected={'hold':'paper_consequence_only','unload':'paper_consequence_only',
          'manual':'paper_consequence_only','inner_gap':'coverage_gap','end_gap':'coverage_gap',
          'overlap':'interval_conflict','foreign_era':'foreign_evidence','foreign_incident':'foreign_evidence',
          'unknown_span':'unknown_witness','unknown_tail':'unknown_witness',
          'different_tail':'different_outcome','different_span':'different_outcome'}
cards={k:record(v) for k,v in expected.items()}
cards['old_request']=record('paper_consequence_only','old_request_review')
cards['no_return']=record('paper_consequence_only','no_return_review')
need(o['cards']==cards)
table={('hold','retained','retained'),('unload','transferred','empty'),
       ('manual','supported','supported')}
sessions={(False,False):'no_return_review',(False,True):'isolated_for_review',
          (True,True):'old_request_review',(True,False):'old_request_review'}
grid={}
for b,a,z in product(('hold','unload','manual'),
                     ('retained','transferred','supported','unknown'),
                     ('retained','empty','supported','unknown')):
    r='different_outcome'
    if (b,a,z) in table:
        r='paper_consequence_only'
    if a=='unknown' or z=='unknown':
        r='unknown_witness'
    for pair,s in sessions.items():
        grid['|'.join((b,a,z,*map(str,pair)))]=record(r,s)
need(o['grid']==grid)
print('14 named cases and 192 independent evidence grid checks passed')
