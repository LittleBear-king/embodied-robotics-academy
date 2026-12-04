"""Independent hand reference for evidence and timing."""
import json,sys
from pathlib import Path
def need(ok,msg):
    if not ok: raise SystemExit(msg)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    need((d['lesson'],d['synthetic'],d['author_archive_read'],d['local_testing'],d['human_evaluation'])==
         ('BF076',True,False,False,False),'scope')
    ids=['author_alignment','author_preference','metadata_only','alignment_replay','same_slots','wrong_endpoint']
    m=d['matrix']
    need([r['id'] for r in m]==ids,'identity')
    need([r['locally_reproducible'] for r in m]==
         ['cite_only','cite_only','inventory_only','method_only','not_tested','not_transferable'],'scope split')
    need([r['author_or_origin'] for r in m]==
         ['author_test','author_test','repository_listing','synthetic_replay','paper_assertion','synthetic_replay'],'provenance')
    need([r['missing'] for r in m]==[
         'local_clock_and_geometry','local_protocol_no_rating','byte_and_schema_inspection',
         'physical_anchor_and_device','local_paired_trace','local_presented_event'],'missing map')
    need([r['endpoint'] for r in m]==['author_platform','author_perception','named_archive',
           'paper_fixture','unobserved_local','paper_send_log'],'endpoint')
    s=d['replay']
    need(s['enqueue']==[10,11,12,13] and s['present_anchor']==[100,104,108,112],'sources')
    for n,t,e,k in (('timely',[100,104,108,112],[0,0,0,0],0),
                    ('late',[102,106,110,114],[2,2,2,2],8),
                    ('missing',[100,None,108,112],[0,None,0,0],0)):
        need(s[n]==t and s[n+'_metric']==dict(residual=e,scored=3 if n=='missing' else 4,planned=4,sum_abs=k),n)
    need(s['enqueue_only']=='unknown_presentation' and s['geometry']=='not_tested','missing endpoint')
    print('BF076: six scoped claims, paired timing counterexamples and unknowns verified')
if __name__=='__main__':main()
